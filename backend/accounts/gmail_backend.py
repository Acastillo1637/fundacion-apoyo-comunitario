"""Django email transport using Gmail's send-only API and OAuth refresh tokens."""
import base64
import json
import time
from email.utils import parseaddr
from smtplib import SMTPException
from urllib.parse import urlencode
from urllib.request import Request, HTTPRedirectHandler, build_opener

from django.conf import settings
from django.core.mail.backends.base import BaseEmailBackend


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise SMTPException('Redirección inesperada del proveedor de correo.')


class EmailBackend(BaseEmailBackend):
    connection = None

    def _post(self, url, data, headers):
        try:
            with build_opener(NoRedirect()).open(Request(url, data=data, headers=headers, method='POST'),
                         timeout=settings.EMAIL_TIMEOUT) as response:
                return json.loads(response.read(65536))
        except Exception:
            # Provider responses can contain tokens or message contents.
            raise SMTPException('No se pudo completar el envío autorizado con Gmail.') from None

    def open(self):
        if self.connection and time.monotonic() < self._expires:
            return False
        if not all([settings.GMAIL_CLIENT_ID, settings.GMAIL_CLIENT_SECRET, settings.GMAIL_REFRESH_TOKEN]):
            raise SMTPException('Falta configurar OAuth de Gmail.')
        result = self._post('https://oauth2.googleapis.com/token', urlencode({
            'client_id': settings.GMAIL_CLIENT_ID,
            'client_secret': settings.GMAIL_CLIENT_SECRET,
            'refresh_token': settings.GMAIL_REFRESH_TOKEN,
            'grant_type': 'refresh_token',
        }).encode(), {'Content-Type': 'application/x-www-form-urlencoded'})
        try:
            token = result['access_token']
            lifetime = int(result['expires_in'])
            if not isinstance(token, str) or not token or '\r' in token or '\n' in token or lifetime <= 0:
                raise ValueError()
        except (KeyError, TypeError, ValueError):
            raise SMTPException('Respuesta OAuth de Gmail inválida.') from None
        self.connection = token
        self._expires = time.monotonic() + max(0, lifetime - 60)
        return True

    def close(self):
        self.connection = None

    def send_messages(self, email_messages):
        sent = 0
        try:
            for message in email_messages:
                if not message.recipients():
                    continue
                if parseaddr(message.from_email)[1].lower() != parseaddr(settings.DEFAULT_FROM_EMAIL)[1].lower():
                    raise SMTPException('Remitente no autorizado para Gmail.')
                self.open()
                mime = message.message()
                # Gmail API has no separate SMTP envelope: preserve BCC recipients.
                if message.bcc:
                    mime['Bcc'] = ', '.join(message.bcc)
                raw = base64.urlsafe_b64encode(mime.as_bytes()).decode('ascii')
                result = self._post('https://gmail.googleapis.com/gmail/v1/users/me/messages/send',
                                    json.dumps({'raw': raw}).encode(),
                                    {'Authorization': 'Bearer ' + self.connection,
                                     'Content-Type': 'application/json'})
                if not result.get('id'):
                    raise SMTPException('Gmail no confirmó la recepción del mensaje.')
                sent += 1
        except SMTPException:
            if not self.fail_silently:
                raise
        finally:
            self.close()
        return sent
