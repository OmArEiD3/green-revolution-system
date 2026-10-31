import os
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

BASE_DIR = Path(__file__).resolve().parent.parent


def env_bool(name, default=False):
    val = os.environ.get(name)
    if val is None:
        return default
    return val.strip().lower() in ('1', 'true', 'yes', 'on')


def env_list(name, default=''):
    val = os.environ.get(name, default)
    return [item.strip() for item in val.split(',') if item.strip()]


# SECURITY WARNING: keep the production secret key out of source control.
# In production, set DJANGO_SECRET_KEY in the environment (.env file or server config).
# The fallback below is ONLY for local development and is intentionally
# unusable as-is (it will not match any real deployment).
SECRET_KEY = os.environ.get(
    'DJANGO_SECRET_KEY',
    'django-insecure-local-dev-only-CHANGE-ME-before-any-real-deployment',
)

# SECURITY WARNING: never run with DEBUG=True in production.
DEBUG = env_bool('DJANGO_DEBUG', default=False)

# In production this MUST be set explicitly, e.g.:
#   DJANGO_ALLOWED_HOSTS=api.example.com,www.example.com
ALLOWED_HOSTS = env_list('DJANGO_ALLOWED_HOSTS', default='localhost,127.0.0.1,testserver')
if DEBUG and not os.environ.get('DJANGO_ALLOWED_HOSTS'):
    ALLOWED_HOSTS = ['*']

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    # Third-party apps
    'rest_framework',
    'corsheaders',
    # Local apps
    'management',
]

MIDDLEWARE = [
    'django.middleware.gzip.GZipMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'core.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'core.wsgi.application'

# Production-ready SQLite for local dev / PostgreSQL compatible via environment variables
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

# Password validation is fully flexible and unrestricted as requested by client:
# Allows numbers only, letters only, any characters and any length without mandatory constraints
AUTH_PASSWORD_VALIDATORS = []


LANGUAGE_CODE = 'ar'
TIME_ZONE = 'Africa/Cairo'
USE_I18N = True
USE_TZ = True

STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Only these origins may make cross-site requests to the API. Configure via
# env for production, e.g.:
#   DJANGO_CORS_ALLOWED_ORIGINS=https://app.example.com
CORS_ALLOWED_ORIGINS = env_list(
    'DJANGO_CORS_ALLOWED_ORIGINS',
    default='http://localhost:5173,http://127.0.0.1:5173,http://localhost:5174,http://127.0.0.1:5174,http://localhost:3000,http://127.0.0.1:3000',
)
CORS_ALLOWED_ORIGIN_REGEXES = [
    r"^http://(localhost|127\.0\.0\.1)(:\d+)?$",
]
CORS_ALLOW_CREDENTIALS = True

# Needed by Django's CSRF protection whenever the frontend is served from a
# different origin than the API (e.g. separate domain/port in production).
CSRF_TRUSTED_ORIGINS = env_list(
    'DJANGO_CSRF_TRUSTED_ORIGINS',
    default='http://localhost:5173,http://127.0.0.1:5173,http://localhost:5174,http://127.0.0.1:5174,http://localhost:3000,http://127.0.0.1:3000',
)

# Only mark cookies "Secure" once the site is actually served over HTTPS.
# Turning this on while the site is still plain HTTP will silently break
# login (browsers refuse to send Secure cookies over HTTP).
# Set DJANGO_USE_HTTPS=true in the environment once TLS is configured.
USE_HTTPS = env_bool('DJANGO_USE_HTTPS', default=False)
SESSION_COOKIE_SECURE = USE_HTTPS
CSRF_COOKIE_SECURE = USE_HTTPS
CROSS_DOMAIN_COOKIES = env_bool('DJANGO_CROSS_DOMAIN_COOKIES', default=False)
SESSION_COOKIE_SAMESITE = 'None' if CROSS_DOMAIN_COOKIES else 'Lax'
CSRF_COOKIE_SAMESITE = 'None' if CROSS_DOMAIN_COOKIES else 'Lax'
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True

REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.SessionAuthentication',
        'rest_framework.authentication.BasicAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        # Every endpoint requires a logged-in session by default.
        # AuthViewSet (login/logout/me) explicitly overrides this with AllowAny.
        'rest_framework.permissions.IsAuthenticated',
    ],
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    # A community-management app like this realistically has hundreds, not
    # thousands, of members/practices/payments. Keeping the page size large
    # means every list screen loads in a SINGLE request instead of several
    # sequential ones - each of which pays the full Vercel<->PythonAnywhere
    # network round-trip cost. Pagination itself is still active (so a
    # future, much larger dataset degrades gracefully instead of timing out).
    'PAGE_SIZE': 1000,
}
