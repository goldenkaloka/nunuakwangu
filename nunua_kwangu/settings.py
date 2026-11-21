import os
from pathlib import Path
from dotenv import load_dotenv

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# Load environment variables from .env file
load_dotenv(BASE_DIR / '.env')

# Quick-start development settings - unsuitable for production
SECRET_KEY = os.getenv('SECRET_KEY', 'django-insecure-nunua-kwangu-dev-secret-key-123456789')
DEBUG = os.getenv('DEBUG', 'True') == 'True'

ALLOWED_HOSTS = [host.strip() for host in os.getenv('ALLOWED_HOSTS', '*').split(',') if host.strip()]

# Behind nginx: trust the forwarded host/proto and the public origins.
USE_X_FORWARDED_HOST = True
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')
CSRF_TRUSTED_ORIGINS = [
    origin.strip()
    for origin in os.getenv('CSRF_TRUSTED_ORIGINS', '').split(',')
    if origin.strip()
]

# Basic production hardening (safe on plain HTTP too).
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = 'same-origin'
X_FRAME_OPTIONS = 'SAMEORIGIN'
CSRF_COOKIE_SECURE = os.getenv('SECURE_COOKIES', 'False') == 'True'
SESSION_COOKIE_SECURE = os.getenv('SECURE_COOKIES', 'False') == 'True'

# Application definition
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.sitemaps',
    
    # Internal project apps
    'apps.accounts',
    'apps.stores',
    'apps.products',
    'apps.orders',
    'apps.events',
    'apps.gateways',
    'apps.dashboard',
    'apps.storefront',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'nunua_kwangu.middleware.NoCacheHTMLMiddleware',
]

ROOT_URLCONF = 'nunua_kwangu.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'apps.stores.context_processors.user_store_context',
                'nunua_kwangu.context_processors.site_seo',
            ],
        },
    },
]

WSGI_APPLICATION = 'nunua_kwangu.wsgi.application'

# Database configuration
# In Docker, DB_HOST=db points to the PostgreSQL container.
# In local development without Docker, it falls back seamlessly to SQLite unless DB_HOST is reachable.
DB_NAME = os.getenv('DB_NAME', 'nunua_kwangu_db')
DB_USER = os.getenv('DB_USER', 'postgres')
DB_PASSWORD = os.getenv('DB_PASSWORD', 'postgres')
DB_HOST = os.getenv('DB_HOST', '')
DB_PORT = os.getenv('DB_PORT', '5432')

# Check if running inside docker or if DB_HOST is 'db' outside docker
import socket
can_resolve_db = False
if DB_HOST:
    try:
        socket.gethostbyname(DB_HOST)
        can_resolve_db = True
    except socket.gaierror:
        can_resolve_db = False

if DB_HOST and can_resolve_db:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': DB_NAME,
            'USER': DB_USER,
            'PASSWORD': DB_PASSWORD,
            'HOST': DB_HOST,
            'PORT': DB_PORT,
        }
    }
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }

# Custom User Model
AUTH_USER_MODEL = 'accounts.User'

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

# Internationalization
LANGUAGE_CODE = 'sw'
TIME_ZONE = 'Africa/Dar_es_Salaam'
USE_I18N = True
USE_TZ = True

# Static files (CSS, JavaScript, Images)
STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'
STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'

# Media files (Uploaded product images, logos, promo banners)
MEDIA_URL = os.getenv('MEDIA_URL', '/media/')
MEDIA_ROOT = BASE_DIR / 'media'

# --- Image compression / WebP settings ---
# Every uploaded product image, logo and banner is resized and converted to
# WebP by nunua_kwangu.imaging.to_webp().
IMAGE_MAX_SIDE = int(os.getenv('IMAGE_MAX_SIDE', '1600'))
IMAGE_WEBP_QUALITY = int(os.getenv('IMAGE_WEBP_QUALITY', '82'))
IMAGE_WEBP_METHOD = int(os.getenv('IMAGE_WEBP_METHOD', '6'))

# --- Media storage: RustFS (S3-compatible) ---
# Set USE_S3_MEDIA=True in production.  Locally we keep the filesystem so
# development and tests do not need RustFS running.
USE_S3_MEDIA = os.getenv('USE_S3_MEDIA', 'False') == 'True'
RUSTFS_ENDPOINT = os.getenv('RUSTFS_ENDPOINT', 'http://rustfs:9000')
RUSTFS_ACCESS_KEY = os.getenv('RUSTFS_ACCESS_KEY', '')
RUSTFS_SECRET_KEY = os.getenv('RUSTFS_SECRET_KEY', '')
RUSTFS_BUCKET = os.getenv('RUSTFS_BUCKET', 'nunua-media')
RUSTFS_REGION = os.getenv('RUSTFS_REGION', 'us-east-1')

AWS_ACCESS_KEY_ID = RUSTFS_ACCESS_KEY
AWS_SECRET_ACCESS_KEY = RUSTFS_SECRET_KEY
AWS_STORAGE_BUCKET_NAME = RUSTFS_BUCKET
AWS_S3_ENDPOINT_URL = RUSTFS_ENDPOINT
AWS_S3_REGION_NAME = RUSTFS_REGION
AWS_S3_ADDRESSING_STYLE = 'path'
AWS_S3_SIGNATURE_VERSION = 's3v4'
AWS_QUERYSTRING_AUTH = False
AWS_S3_FILE_OVERWRITE = False
AWS_DEFAULT_ACL = None
AWS_S3_OBJECT_PARAMETERS = {
    'CacheControl': 'public, max-age=31536000, immutable',
}

if USE_S3_MEDIA:
    STORAGES = {
        'default': {'BACKEND': 'nunua_kwangu.storage.PublicMediaStorage'},
        'staticfiles': {
            'BACKEND': 'whitenoise.storage.CompressedManifestStaticFilesStorage'
        },
    }
else:
    STORAGES = {
        'default': {'BACKEND': 'django.core.files.storage.FileSystemStorage'},
        'staticfiles': {
            'BACKEND': 'whitenoise.storage.CompressedManifestStaticFilesStorage'
        },
    }

# Allow phone photos and banner uploads without rejecting the request.
DATA_UPLOAD_MAX_MEMORY_SIZE = int(os.getenv('DATA_UPLOAD_MAX_MEMORY_SIZE', '26214400'))
FILE_UPLOAD_MAX_MEMORY_SIZE = int(os.getenv('FILE_UPLOAD_MAX_MEMORY_SIZE', '10485760'))

# Default primary key field type
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Authentication URLs
LOGIN_URL = 'accounts:login'
LOGIN_REDIRECT_URL = 'dashboard:overview'
LOGOUT_REDIRECT_URL = 'accounts:login'

# Redis & Celery Configuration (Event-Driven Broker)
REDIS_URL = os.getenv('REDIS_URL', 'redis://localhost:6379/0')
CELERY_BROKER_URL = os.getenv('CELERY_BROKER_URL', REDIS_URL)
CELERY_RESULT_BACKEND = os.getenv('CELERY_RESULT_BACKEND', REDIS_URL)
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'
CELERY_TIMEZONE = TIME_ZONE

# If Celery worker is unavailable in local dev, execute tasks eagerly (synchronously without crashing)
CELERY_TASK_ALWAYS_EAGER = os.getenv('CELERY_ALWAYS_EAGER', 'False') == 'True'

# Gateway Configurations
SMS_GATEWAY_PROVIDER = os.getenv('SMS_GATEWAY_PROVIDER', 'console')
PAYMENT_GATEWAY_PROVIDER = os.getenv('PAYMENT_GATEWAY_PROVIDER', 'malipopay')

# MalipoPay Gateway Configuration
MALIPOPAY_API_TOKEN = os.getenv('MALIPOPAY_API_TOKEN', '')
MALIPOPAY_ENVIRONMENT = os.getenv('MALIPOPAY_ENVIRONMENT', 'sandbox')
MALIPOPAY_BASE_URL = os.getenv('MALIPOPAY_BASE_URL', 'https://core-prod.malipopay.co.tz')
MALIPOPAY_WEBHOOK_SECRET = os.getenv('MALIPOPAY_WEBHOOK_SECRET', '')

BASE_URL = os.getenv('BASE_URL', 'http://localhost:8000')
PLATFORM_NAME = os.getenv('PLATFORM_NAME', 'Nunua Kwangu')

# --- Nunua Kwangu Platform Support / Donate Settings ---
PLATFORM_SUPPORT_PHONE = os.getenv('PLATFORM_SUPPORT_PHONE', '0616622485')
PLATFORM_LIPA_NUMBER = os.getenv('PLATFORM_LIPA_NUMBER', '0616622485')
PLATFORM_LIPA_NAME = os.getenv('PLATFORM_LIPA_NAME', 'NUNUA KWANGU')
PLATFORM_LIPA_TYPE = os.getenv('PLATFORM_LIPA_TYPE', 'M-Pesa / Tigo / Airtel')
PLATFORM_DONATE_URL = os.getenv('PLATFORM_DONATE_URL', 'https://app.malipopay.co.tz/pay/donatenunuakwangu')
SUBSCRIPTION_AMOUNT_TZS = int(os.getenv('SUBSCRIPTION_AMOUNT_TZS', '1000'))

# Container-friendly logging (gunicorn/celery write to stdout/stderr).
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {name} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
    },
    'root': {
        'handlers': ['console'],
        'level': os.getenv('LOG_LEVEL', 'INFO'),
    },
}
