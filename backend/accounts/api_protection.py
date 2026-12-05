"""Shared API budgets and sanitized transient failures; never retries writes."""
import logging
import time

from django.conf import settings
from django.db import OperationalError
from django.http import JsonResponse
from django.utils.deprecation import MiddlewareMixin
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler

logger = logging.getLogger('fundacion.api')


def database_failure(exc):
    if not isinstance(exc, OperationalError):
        return None
    cause = exc.__cause__
    code = getattr(cause, 'sqlstate', None)
    if code in {'40001', '40P01', '55P03'}:
        return 409, 'concurrent_conflict', 'Otra operación está modificando estos datos. Recarga su estado antes de volver a intentarlo.'
    return 503, 'database_unavailable', 'El servicio está ocupado o no pudo conectarse. Comprueba el estado antes de repetir una operación.'


def exception_handler(exc, context):
    failure = database_failure(exc)
    if failure:
        status, code, detail = failure
        logger.warning('database_failure status=%s code=%s', status, code)
        return Response({'detail': detail, 'code': code}, status=status)
    return drf_exception_handler(exc, context)


class ApiProtectionMiddleware(MiddlewareMixin):
    def process_request(self, request):
        if not request.path.startswith('/api/') or request.path.startswith('/api/health/'):
            return None
        request.api_started_at = time.monotonic()
        try:
            length = int(request.META.get('CONTENT_LENGTH') or 0)
        except ValueError:
            return JsonResponse({'detail': 'Tamaño de solicitud no válido.'}, status=400)
        multipart = request.content_type == 'multipart/form-data'
        maximum = settings.DOCUMENT_MAX_BYTES + 65536 if multipart else settings.DATA_UPLOAD_MAX_MEMORY_SIZE
        if length < 0 or length > maximum:
            return JsonResponse({'detail': 'La solicitud supera el tamaño permitido.', 'code': 'request_too_large'}, status=413)
        from .views import limited
        try:
            authenticated = request.user.is_authenticated
            identity = f'user:{request.user.pk}' if authenticated else 'ip:' + request.META.get('REMOTE_ADDR', '')
            read = request.method in {'GET', 'HEAD', 'OPTIONS'}
            # Authentication keeps its own account and broad network budgets.
            # Authenticated users sharing an IP do not share the API user budget.
            scope, limit = ('read', 600) if read else ('write', 120)
            if not authenticated:
                limit = 240 if read else 600
            if '/matching/' in request.path or request.path.endswith('/candidates/'):
                scope, limit = 'matching', 30
            exceeded = limited(request, 'api-' + scope, limit, identity=identity, window_seconds=60)
        except OperationalError as exc:
            return self.process_exception(request, exc)
        if exceeded:
            response = JsonResponse({'detail': 'Has realizado muchas solicitudes. Espera un minuto antes de continuar.', 'code': 'rate_limited'}, status=429)
            response['Retry-After'] = '60'
            return response

    def process_exception(self, request, exception):
        if request.path.startswith('/api/') and (failure := database_failure(exception)):
            status, code, detail = failure
            logger.warning('database_failure status=%s code=%s', status, code)
            return JsonResponse({'detail': detail, 'code': code}, status=status)

    def process_response(self, request, response):
        started = getattr(request, 'api_started_at', None)
        if started is not None:
            duration = time.monotonic() - started
            if response.status_code in {409, 429} or response.status_code >= 500 or duration >= 2:
                # No URI, query string, SQL, body, email, token or document name.
                logger.warning('api_result method=%s status=%s duration_ms=%d', request.method, response.status_code, round(duration * 1000))
        return response
