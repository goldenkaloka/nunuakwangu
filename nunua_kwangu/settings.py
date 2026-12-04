import os
import socket
from decimal import Decimal
from pathlib import Path

from celery.schedules import crontab
from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# Load environment variables from .env file
load_dotenv(BASE_DIR / '.env')

# Quick-start development settings - unsuitable for production
SECRET_KEY = os.getenv('SECRET_KEY', '')
DEBUG = os.getenv('DEBUG', 'False') == 'True'

if not SECRET_KEY:
    if DEBUG:
        SECRET_KEY = 'django-insecure-nunua-kwangu-dev-secret-key-123456789'
    else:
        raise ImproperlyConfigured('SECRET_KEY must be set when DEBUG=False')

ALLOWED_HOSTS = [host.strip() for host in os.getenv('ALLOWED_HOSTS', 'localhost,127.0.0.1').split(',') if host.strip()]
if not DEBUG and not ALLOWED_HOSTS:
    raise ImproperlyConfigured('ALLOWED_HOSTS must be set when DEBUG=False')
if not DEBUG and '*' in ALLOWED_HOSTS:
    raise ImproperlyConfigured("Wildcard '*' is not allowed in ALLOWED_HOSTS when DEBUG=False")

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
SECURE_REFERRER_POLICY = 'strict-origin-when-cross-origin'
X_FRAME_OPTIONS = 'DENY'
SECURE_COOKIES = os.getenv('SECURE_COOKIES', 'False' if DEBUG else 'True') == 'True'
CSRF_COOKIE_SECURE = SECURE_COOKIES
SESSION_COOKIE_SECURE = SECURE_COOKIES

# Application definition
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.sitemaps',
    'django.contrib.humanize',

    # Third-party
    'axes',

    # Internal project apps
    'apps.accounts',
    'apps.stores',
    'apps.products',
    'apps.orders',
    'apps.events',
    'apps.gateways',
    'apps.dashboard',
    'apps.storefront',
    'apps.api',
    'apps.feed',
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
    'axes.middleware.AxesMiddleware',
    'apps.api.middleware.SellerApiCorsMiddleware',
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

AUTHENTICATION_BACKENDS = [
    'axes.backends.AxesStandaloneBackend',
    'apps.accounts.backends.PhoneOrUsernameBackend',
]

# --- Login brute-force protection (django-axes) ---
# The middleware and the auth backend each record a failure, so the effective
# number of wrong-password tries before lockout is about half this value.
AXES_FAILURE_LIMIT = int(os.getenv('AXES_FAILURE_LIMIT', '10'))
AXES_COOLOFF_TIME = int(os.getenv('AXES_COOLOFF_TIME_HOURS', '1'))
# Lock a username+IP pair, not an entire shared IP (NAT) for every user.
AXES_LOCKOUT_PARAMETERS = [['username', 'ip_address']]
AXES_RESET_ON_SUCCESS = True
AXES_ENABLE_ACCESS_FAILURE_LOG = True
AXES_LOCKOUT_TEMPLATE = 'accounts/lockout.html'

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

# --- Seller payouts ---
# Muuzaji anaweza kutoa kuanzia kiasi hiki; chini ya hapo salio linakusanywa.
MIN_PAYOUT_TZS = Decimal(os.getenv('MIN_PAYOUT_TZS', '30000'))
# Saa za kutuma malipo kiotomatiki (Africa/Dar_es_Salaam): 6:00 mchana na 6:00 usiku.
SELLER_PAYOUT_HOURS = (12, 18)

CELERY_BEAT_SCHEDULE = {
    f'seller-payout-{hour:02d}00': {
        'task': 'apps.orders.tasks.task_process_scheduled_payouts',
        'schedule': crontab(hour=hour, minute=0),
    }
    for hour in SELLER_PAYOUT_HOURS
}

# Gateway Configurations
SMS_GATEWAY_PROVIDER = os.getenv('SMS_GATEWAY_PROVIDER', 'console')
PAYMENT_GATEWAY_PROVIDER = os.getenv('PAYMENT_GATEWAY_PROVIDER', 'malipopay')

# Beem Africa SMS (same account/sender as OrbitR)
BEEM_API_KEY = os.getenv('BEEM_API_KEY', '')
BEEM_SECRET_KEY = os.getenv('BEEM_SECRET_KEY', '')
BEEM_SENDER_ID = os.getenv('BEEM_SENDER_ID', 'NUNUAKWANGU')
BEEM_BASE_URL = os.getenv('BEEM_BASE_URL', 'https://apisms.beem.africa')
BEEM_TIMEOUT = float(os.getenv('BEEM_TIMEOUT', '30'))
BEEM_RETRIES = int(os.getenv('BEEM_RETRIES', '2'))

# Send order/dispatch SMS only when enabled (each message costs credits).
SMS_OPERATIONAL_ENABLED = os.getenv('SMS_OPERATIONAL_ENABLED', 'True') == 'True'

# MalipoPay Gateway Configuration
MALIPOPAY_API_TOKEN = os.getenv('MALIPOPAY_API_TOKEN', '')
MALIPOPAY_ENVIRONMENT = os.getenv('MALIPOPAY_ENVIRONMENT', 'sandbox')
MALIPOPAY_BASE_URL = os.getenv('MALIPOPAY_BASE_URL', 'https://core-prod.malipopay.co.tz')
MALIPOPAY_WEBHOOK_SECRET = os.getenv('MALIPOPAY_WEBHOOK_SECRET', '')

# WisoPay Gateway Configuration — https://wisopay.io/docs
# Kitufe cha sandbox huanza na dpay_test_, cha live na dpay_live_.
WISOPAY_API_KEY = os.getenv('WISOPAY_API_KEY', '')
WISOPAY_BASE_URL = os.getenv('WISOPAY_BASE_URL', 'https://api.wisopay.io')
WISOPAY_WEBHOOK_SECRET = os.getenv('WISOPAY_WEBHOOK_SECRET', '')
WISOPAY_TIMEOUT = float(os.getenv('WISOPAY_TIMEOUT', '20'))

BASE_URL = os.getenv('BASE_URL', 'http://localhost:8000')
PLATFORM_NAME = os.getenv('PLATFORM_NAME', 'Nunua Kwangu')

# --- Nunua Kwangu Platform Support / Donate Settings ---
PLATFORM_SUPPORT_PHONE = os.getenv('PLATFORM_SUPPORT_PHONE', '0616622485')
PLATFORM_LIPA_NUMBER = os.getenv('PLATFORM_LIPA_NUMBER', '0616622485')
PLATFORM_LIPA_NAME = os.getenv('PLATFORM_LIPA_NAME', 'NUNUA KWANGU')
PLATFORM_LIPA_TYPE = os.getenv('PLATFORM_LIPA_TYPE', 'M-Pesa / Tigo / Airtel')
PLATFORM_DONATE_URL = os.getenv('PLATFORM_DONATE_URL', 'https://app.malipopay.co.tz/pay/donatenunuakwangu')
PLATFORM_SUPPORT_EMAIL = os.getenv('PLATFORM_SUPPORT_EMAIL', 'msaada@nunuakwangu.com')
SUBSCRIPTION_AMOUNT_TZS = int(os.getenv('SUBSCRIPTION_AMOUNT_TZS', '1000'))

# --- Cloudflare Turnstile (optional registration captcha) ---
TURNSTILE_SITE_KEY = os.getenv('TURNSTILE_SITE_KEY', '')
TURNSTILE_SECRET_KEY = os.getenv('TURNSTILE_SECRET_KEY', '')

# --- Privacy-friendly analytics (optional: Plausible/Umami script) ---
ANALYTICS_SCRIPT_URL = os.getenv('ANALYTICS_SCRIPT_URL', '')
ANALYTICS_DOMAIN = os.getenv('ANALYTICS_DOMAIN', '')

# --- Error monitoring (optional) ---
SENTRY_DSN = os.getenv('SENTRY_DSN', '')
SENTRY_ENVIRONMENT = os.getenv('SENTRY_ENVIRONMENT', 'production' if not DEBUG else 'development')
if SENTRY_DSN:
    try:
        import sentry_sdk
        from sentry_sdk.integrations.celery import CeleryIntegration
        from sentry_sdk.integrations.django import DjangoIntegration

        sentry_sdk.init(
            dsn=SENTRY_DSN,
            environment=SENTRY_ENVIRONMENT,
            integrations=[DjangoIntegration(), CeleryIntegration()],
            traces_sample_rate=float(os.getenv('SENTRY_TRACES_SAMPLE_RATE', '0.0')),
            send_default_pii=False,
        )
    except ImportError:
        pass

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
