"""Production settings for StockFlow (fail-closed)."""

from django.core.exceptions import ImproperlyConfigured

from .base import *  # noqa: F403
from .base import env

DEBUG = False

_FORBIDDEN_SECRET_PREFIXES = (
    "replace-with",
    "django-insecure",
    "local-dev",
    "changeme",
)

SECRET_KEY = env.str("SECRET_KEY", default="").strip()
if (
    not SECRET_KEY
    or len(SECRET_KEY) < 50
    or any(SECRET_KEY.lower().startswith(prefix) for prefix in _FORBIDDEN_SECRET_PREFIXES)
):
    raise ImproperlyConfigured(
        "SECRET_KEY must be set to a strong random value (>=50 chars) in production."
    )

DATABASE_URL = env.str("DATABASE_URL", default="").strip()
if not DATABASE_URL or not (
    DATABASE_URL.startswith("postgres://") or DATABASE_URL.startswith("postgresql://")
):
    raise ImproperlyConfigured(
        "DATABASE_URL must be set to a PostgreSQL URL (postgres:// or postgresql://) in production."
    )

DATABASES = {
    "default": env.db("DATABASE_URL"),
}
DATABASES["default"]["CONN_MAX_AGE"] = env.int("DB_CONN_MAX_AGE", default=60)
DATABASES["default"]["CONN_HEALTH_CHECKS"] = True

ALLOWED_HOSTS = env.list("ALLOWED_HOSTS", default=[])
if not ALLOWED_HOSTS:
    raise ImproperlyConfigured("ALLOWED_HOSTS must be explicitly configured in production.")

CSRF_TRUSTED_ORIGINS = env.list("CSRF_TRUSTED_ORIGINS", default=[])
CORS_ALLOWED_ORIGINS = env.list("CORS_ALLOWED_ORIGINS", default=[])

REDIS_URL = env.str("REDIS_URL", default="").strip()
if not REDIS_URL:
    raise ImproperlyConfigured(
        "REDIS_URL must be configured in production for shared rate-limiting cache."
    )

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": REDIS_URL,
    }
}

# Transport & Security Headers
SECURE_SSL_REDIRECT = True
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SESSION_COOKIE_HTTPONLY = True
X_FRAME_OPTIONS = "DENY"
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True

# Static files via WhiteNoise
STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}
