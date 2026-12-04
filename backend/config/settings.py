import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent
DEPLOYMENT_TARGET = os.environ.get('DEPLOYMENT_TARGET', 'vercel' if os.environ.get('VERCEL') == '1' else 'server')
if DEPLOYMENT_TARGET not in ['server', 'vercel'] or (os.environ.get('VERCEL') == '1' and DEPLOYMENT_TARGET != 'vercel'):
    raise ImproperlyConfigured('DEPLOYMENT_TARGET debe coincidir con el entorno real: server o vercel.')
DEBUG = os.environ.get('DJANGO_DEBUG', 'false').lower() == 'true'
SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY', '')
if not SECRET_KEY:
    raise ImproperlyConfigured('Define DJANGO_SECRET_KEY en el entorno.')
ALLOWED_HOSTS = [host.strip() for host in os.environ.get('DJANGO_ALLOWED_HOSTS', 'localhost,127.0.0.1').split(',') if host.strip()]
FOUNDATION_NAME = os.environ.get('FOUNDATION_NAME', 'Fundación Apoyo Comunitario')
DATA_RETENTION_NOTICE = os.environ.get('DATA_RETENTION_NOTICE', '')
CSRF_TRUSTED_ORIGINS = [
    origin.strip() for origin in os.environ.get(
        'DJANGO_CSRF_TRUSTED_ORIGINS',
        'http://127.0.0.1:5173,http://localhost:5173' if DEBUG else '',
    ).split(',') if origin.strip()
]
if DEBUG:
    # Vite can use 5174 when another local instance already occupies 5173.
    # Cookies are shared across ports, but Django checks the complete origin.
    CSRF_TRUSTED_ORIGINS = list(dict.fromkeys([
        *CSRF_TRUSTED_ORIGINS,
        'http://127.0.0.1:5173', 'http://localhost:5173',
        'http://127.0.0.1:5174', 'http://localhost:5174',
    ]))
CSRF_FAILURE_VIEW = 'accounts.views.csrf_failure'
INSTALLED_APPS = [
    'django.contrib.admin', 'django.contrib.auth', 'django.contrib.contenttypes',
    'django.contrib.sessions', 'django.contrib.messages', 'django.contrib.staticfiles',
    'rest_framework', 'allauth', 'allauth.account', 'allauth.mfa', 'accounts', 'volunteers', 'documents', 'activities',
]
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'accounts.middleware.ApiCacheControlMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'accounts.middleware.SessionVersionMiddleware',
    'allauth.account.middleware.AccountMiddleware',
    'accounts.middleware.AdminMfaMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]
ROOT_URLCONF = 'config.urls'
TEMPLATES = [{
    'BACKEND': 'django.template.backends.django.DjangoTemplates',
    'DIRS': [BASE_DIR / 'templates'], 'APP_DIRS': True,
    'OPTIONS': {'context_processors': [
        'django.template.context_processors.request',
        'django.contrib.auth.context_processors.auth',
        'django.contrib.messages.context_processors.messages',
        'accounts.context_processors.account_environment',
    ]},
}]
WSGI_APPLICATION = 'config.wsgi.application'
if os.environ.get('DATABASE_ENGINE', 'postgresql') == 'sqlite':
    if not DEBUG:
        raise ImproperlyConfigured('SQLite solo se permite en desarrollo.')
    DATABASES = {'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': BASE_DIR / 'dev.sqlite3'}}
else:
    DATABASES = {'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': os.environ.get('POSTGRES_DB', 'fundacion'),
        'USER': os.environ.get('POSTGRES_USER', 'fundacion_app'),
        'PASSWORD': os.environ.get('POSTGRES_PASSWORD', ''),
        'HOST': os.environ.get('POSTGRES_HOST', '127.0.0.1'),
        'PORT': os.environ.get('POSTGRES_PORT', '5432'),
        # Return connections to a bounded per-process pool after each request.
        # This avoids both a TLS handshake per request and unbounded thread-local
        # connections. Supabase's transaction pooler still handles server reuse.
        'CONN_MAX_AGE': 0,
        'CONN_HEALTH_CHECKS': True,
        'DISABLE_SERVER_SIDE_CURSORS': os.environ.get('POSTGRES_PORT', '5432') == '6543',
        'OPTIONS': {'sslmode': os.environ.get('POSTGRES_SSLMODE', 'prefer'), 'connect_timeout': 10,
                    'prepare_threshold': None,
                    'pool': {'min_size': 0 if DEPLOYMENT_TARGET == 'vercel' else 1,
                             'max_size': 2 if DEPLOYMENT_TARGET == 'vercel' else 4, 'timeout': 10, 'max_idle': 60}},
    }}
    if os.environ.get('POSTGRES_SSLROOTCERT'):
        DATABASES['default']['OPTIONS']['sslrootcert'] = os.environ['POSTGRES_SSLROOTCERT']
AUTH_USER_MODEL = 'accounts.User'
AUTHENTICATION_BACKENDS = ['accounts.backends.OptimizedModelBackend', 'django.contrib.auth.backends.ModelBackend', 'allauth.account.auth_backends.AuthenticationBackend']
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator', 'OPTIONS': {'min_length': 12}},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]
ACCOUNT_USER_MODEL_USERNAME_FIELD = None
ACCOUNT_LOGIN_METHODS = {'email'}
ACCOUNT_SIGNUP_FIELDS = ['email*', 'password1*', 'password2*']
ACCOUNT_EMAIL_VERIFICATION = 'none'
ACCOUNT_FORMS = {'reset_password': 'accounts.forms.PrimaryEmailResetForm'}
ACCOUNT_PREVENT_ENUMERATION = True
ACCOUNT_LOGIN_BY_CODE_ENABLED = False
ACCOUNT_LOGOUT_ON_GET = False
MFA_SUPPORTED_TYPES = ['totp', 'recovery_codes']
MFA_ADAPTER = 'accounts.mfa_adapter.FoundationMFAAdapter'
MFA_RECOVERY_CODES_SHOW_ONCE = True
MFA_TOTP_ISSUER = FOUNDATION_NAME
ACCOUNT_ADAPTER = 'accounts.adapter.FoundationAccountAdapter'
LOGIN_REDIRECT_URL = '/'
ACCOUNT_LOGOUT_REDIRECT_URL = '/'
EMAIL_BACKEND = os.environ.get('EMAIL_BACKEND', 'django.core.mail.backends.console.EmailBackend' if DEBUG else 'django.core.mail.backends.smtp.EmailBackend')
EMAIL_HOST = os.environ.get('EMAIL_HOST', '')
EMAIL_PORT = int(os.environ.get('EMAIL_PORT', '587'))
EMAIL_HOST_USER = os.environ.get('EMAIL_HOST_USER', '')
EMAIL_HOST_PASSWORD = os.environ.get('EMAIL_HOST_PASSWORD', '')
EMAIL_USE_SSL = os.environ.get('EMAIL_USE_SSL', 'false').lower() == 'true'
EMAIL_USE_TLS = os.environ.get('EMAIL_USE_TLS', 'false' if EMAIL_USE_SSL else 'true').lower() == 'true'
if EMAIL_USE_TLS and EMAIL_USE_SSL:
    raise ImproperlyConfigured('EMAIL_USE_TLS y EMAIL_USE_SSL son excluyentes: activa solo uno.')
EMAIL_TIMEOUT = 10
GMAIL_CLIENT_ID = os.environ.get('GMAIL_CLIENT_ID', '')
GMAIL_CLIENT_SECRET = os.environ.get('GMAIL_CLIENT_SECRET', '')
GMAIL_REFRESH_TOKEN = os.environ.get('GMAIL_REFRESH_TOKEN', '')
PUBLIC_APP_URL = (os.environ.get('PUBLIC_APP_URL') or ('http://127.0.0.1:5173' if DEBUG else '')).rstrip('/')
DEFAULT_FROM_EMAIL = os.environ.get('DEFAULT_FROM_EMAIL', 'no-reply@localhost')
LANGUAGE_CODE = 'es-cl'
TIME_ZONE = 'America/Santiago'
USE_I18N = True
USE_TZ = True
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = 'Lax'
SESSION_COOKIE_SECURE = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG
SESSION_COOKIE_AGE = 60 * 60 * 8
SESSION_SAVE_EVERY_REQUEST = False
SECURE_SSL_REDIRECT = not DEBUG
if os.environ.get('DJANGO_TRUST_PROXY', 'false').lower() == 'true':
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
SECURE_HSTS_SECONDS = 31536000 if not DEBUG else 0
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = 'strict-origin-when-cross-origin'
X_FRAME_OPTIONS = 'DENY'
DATA_UPLOAD_MAX_MEMORY_SIZE = 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 1024 * 1024
FILE_UPLOAD_HANDLERS = [
    'documents.upload_handlers.BoundedUploadHandler',
    'django.core.files.uploadhandler.MemoryFileUploadHandler',
    'django.core.files.uploadhandler.TemporaryFileUploadHandler',
]
PRIVATE_DOCUMENT_ROOT = Path(os.environ.get('PRIVATE_DOCUMENT_ROOT') or BASE_DIR / 'private_media' / 'documents')
DOCUMENT_STORAGE_BACKEND = os.environ.get('DOCUMENT_STORAGE_BACKEND', 'filesystem')
if DOCUMENT_STORAGE_BACKEND not in ['filesystem', 'supabase']:
    raise ImproperlyConfigured('DOCUMENT_STORAGE_BACKEND debe ser filesystem o supabase.')
if DEPLOYMENT_TARGET == 'vercel' and DOCUMENT_STORAGE_BACKEND != 'supabase':
    raise ImproperlyConfigured('Vercel requiere Storage privado persistente; no puede usar el disco local.')
SUPABASE_URL = os.environ.get('SUPABASE_URL', '')
SUPABASE_SERVICE_ROLE_KEY = os.environ.get('SUPABASE_SERVICE_ROLE_KEY', '')
SUPABASE_PRIVATE_BUCKET = os.environ.get('SUPABASE_PRIVATE_BUCKET', 'volunteer-documents')
DOCUMENT_MAX_BYTES = 10 * 1024 * 1024
DOCUMENT_USER_QUOTA_BYTES = 50 * 1024 * 1024
DOCUMENT_MAX_VERSIONS = 100
MAP_TILE_URL = os.environ.get('MAP_TILE_URL', 'https://tile.openstreetmap.org/{z}/{x}/{y}.png')
GEOCODING_URL = os.environ.get('GEOCODING_URL', 'https://nominatim.openstreetmap.org/search')
GEOCODING_USER_AGENT = os.environ.get('GEOCODING_USER_AGENT', 'FundacionApoyoComunitario-PRO12/1.0')
GEOAPIFY_API_KEY = os.environ.get('GEOAPIFY_API_KEY', '').strip()
DOCUMENT_SCAN_REQUIRED = not DEBUG
CLAMAV_HOST = os.environ.get('CLAMAV_HOST', '')
CLAMAV_PORT = int(os.environ.get('CLAMAV_PORT', '3310'))
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': ['rest_framework.authentication.SessionAuthentication'],
    'DEFAULT_PERMISSION_CLASSES': ['rest_framework.permissions.IsAuthenticated'],
    'DEFAULT_RENDERER_CLASSES': ['rest_framework.renderers.JSONRenderer'],
}
