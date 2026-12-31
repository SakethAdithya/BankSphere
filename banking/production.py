import os

from .settings import *


DEBUG = False

SECRET_KEY = os.environ['SECRET_KEY']

DOMAIN = os.environ['RAILWAY_PUBLIC_DOMAIN']

ALLOWED_HOSTS = [DOMAIN]

CSRF_TRUSTED_ORIGINS = [
    f'https://{DOMAIN}',
]


# Production MySQL database

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': os.environ['DB_NAME'],
        'USER': os.environ['DB_USER'],
        'PASSWORD': os.environ['DB_PASSWORD'],
        'HOST': os.environ['DB_HOST'],
        'PORT': os.environ['DB_PORT'],
        'CONN_MAX_AGE': 0,
        'OPTIONS': {
            'charset': 'utf8mb4',
        },
    }
}


# WhiteNoise middleware

MIDDLEWARE = list(MIDDLEWARE)

if 'whitenoise.middleware.WhiteNoiseMiddleware' not in MIDDLEWARE:
    MIDDLEWARE.insert(
        MIDDLEWARE.index(
            'django.middleware.security.SecurityMiddleware'
        ) + 1,
        'whitenoise.middleware.WhiteNoiseMiddleware'
    )


# Static files

STATIC_URL = '/static/'

STATIC_ROOT = BASE_DIR / 'staticfiles'

STORAGES = {
    'default': {
        'BACKEND': 'django.core.files.storage.FileSystemStorage',
    },
    'staticfiles': {
        'BACKEND':
            'whitenoise.storage.CompressedManifestStaticFilesStorage',
    },
}


# Production security

SECURE_PROXY_SSL_HEADER = (
    'HTTP_X_FORWARDED_PROTO',
    'https'
)

SECURE_SSL_REDIRECT = True

SESSION_COOKIE_SECURE = True

CSRF_COOKIE_SECURE = True

SESSION_COOKIE_HTTPONLY = True

SECURE_CONTENT_TYPE_NOSNIFF = True

X_FRAME_OPTIONS = 'DENY'

SECURE_HSTS_SECONDS = int(
    os.getenv('HSTS_SECONDS', '0')
)

SECURE_HSTS_INCLUDE_SUBDOMAINS = False

SECURE_HSTS_PRELOAD = False