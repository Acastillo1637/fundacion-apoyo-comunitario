"""Private, server-only Storage access; never returns public or signed URLs."""
import io
import json
import re
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from rest_framework.exceptions import APIException


class StorageUnavailable(APIException):
    status_code = 503
    default_detail = 'El almacenamiento privado no está disponible. Intenta nuevamente más tarde.'


class NoRedirects(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class SupabasePrivateStorage:
    def __init__(self):
        origin = urlsplit(settings.SUPABASE_URL)
        if (origin.scheme != 'https' or not origin.hostname or not origin.hostname.endswith('.supabase.co')
                or origin.username or origin.password or origin.port not in [None, 443]
                or origin.path not in ['', '/'] or origin.query or origin.fragment):
            raise ImproperlyConfigured('SUPABASE_URL debe ser el origen HTTPS del proyecto Supabase.')
        if not settings.SUPABASE_SERVICE_ROLE_KEY:
            raise ImproperlyConfigured('Falta la credencial privada de Storage en el backend.')
        self.bucket = settings.SUPABASE_PRIVATE_BUCKET
        if not re.fullmatch(r'[a-z0-9][a-z0-9_-]{0,62}', self.bucket):
            raise ImproperlyConfigured('Nombre de bucket privado inválido.')
        self.base = f'https://{origin.netloc}/storage/v1'
        self.client = build_opener(NoRedirects())

    @staticmethod
    def validate_name(name):
        # Generated UUID names only: no directories, URLs or caller-selected paths.
        if not isinstance(name, str) or not re.fullmatch(r'[0-9a-f]{32}\.(pdf|png|jpg|jpeg)', name):
            raise StorageUnavailable()
        return name

    def request(self, method, path, data=None, content_type='application/json', limit=65536, missing_ok=False):
        key = settings.SUPABASE_SERVICE_ROLE_KEY
        request = Request(self.base + path, data=data, method=method, headers={
            'apikey': key, 'Authorization': 'Bearer ' + key,
            'Content-Type': content_type, 'Cache-Control': 'no-store', 'x-upsert': 'false',
        })
        try:
            with self.client.open(request, timeout=15) as response:
                body = response.read(limit + 1)
                if len(body) > limit:
                    raise StorageUnavailable()
                return body
        except HTTPError as exc:
            if exc.code == 404 and missing_ok:
                raise FileNotFoundError() from None
            if exc.code == 400 and missing_ok:
                # Storage may wrap an object 404 inside an HTTP 400 response.
                # Do not treat authentication, bucket or other failures as absent objects.
                try:
                    details = json.loads(exc.read(4096))
                    if (str(details.get('statusCode')) == '404'
                            and details.get('error') == 'not_found'
                            and details.get('message') == 'Object not found'):
                        raise FileNotFoundError() from None
                except (ValueError, TypeError, AttributeError):
                    pass
            raise StorageUnavailable() from None
        except (URLError, OSError, ValueError):
            raise StorageUnavailable() from None

    def check_private_bucket(self):
        try:
            metadata = json.loads(self.request('GET', f'/bucket/{self.bucket}'))
        except (ValueError, TypeError):
            raise StorageUnavailable() from None
        if not isinstance(metadata, dict) or metadata.get('public') is not False or metadata.get('id') != self.bucket:
            raise StorageUnavailable()

    def save(self, name, content):
        self.validate_name(name)
        self.check_private_bucket()
        data = content.read(settings.DOCUMENT_MAX_BYTES + 1)
        if not data or len(data) > settings.DOCUMENT_MAX_BYTES:
            raise StorageUnavailable()
        mime = {'pdf':'application/pdf', 'png':'image/png', 'jpg':'image/jpeg', 'jpeg':'image/jpeg'}[name.rsplit('.', 1)[1]]
        self.request('POST', f'/object/{self.bucket}/{name}', data=data, content_type=mime)
        return name

    def open(self, name, mode='rb'):
        self.validate_name(name)
        if mode != 'rb':
            raise StorageUnavailable()
        self.check_private_bucket()
        data = self.request('GET', f'/object/authenticated/{self.bucket}/{name}',
                            limit=settings.DOCUMENT_MAX_BYTES, missing_ok=True)
        return io.BytesIO(data)

    def delete(self, name):
        self.validate_name(name)
        self.check_private_bucket()
        self.request('DELETE', f'/object/{self.bucket}', json.dumps({'prefixes':[name]}).encode())
