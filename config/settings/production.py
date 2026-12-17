"""Settings for the live site. ``wsgi.py`` and ``asgi.py`` use these by default.

Every value that differs between installs, or is secret, comes from an
environment variable. If any required one is missing, the app stops at once
with a message listing all of them, instead of starting half-configured.
The full list is in "Reference: settings and secrets" in docs/LAUNCH_ROADMAP.md.
"""

import os

import certifi
from django.core.exceptions import ImproperlyConfigured

from config.csp import content_security_policy
from config.database import database_from_url

from .base import *  # noqa: F403

REQUIRED_SETTINGS = [
    "SECRET_KEY",
    "ALLOWED_HOSTS",
    "CSRF_TRUSTED_ORIGINS",
    "DATABASE_URL",
    "OIDC_ISSUER",
    "OIDC_CLIENT_ID",
    "OIDC_CLIENT_SECRET",
]

_missing = [name for name in REQUIRED_SETTINGS if not os.environ.get(name, "").strip()]
if _missing:
    raise ImproperlyConfigured(
        "Production settings can't start. Missing environment variables: "
        + ", ".join(_missing)
        + '. See "Reference: settings and secrets" in docs/LAUNCH_ROADMAP.md.'
    )


def _split_list(value):
    """Turn "a.example, b.example" into ["a.example", "b.example"]."""
    return [item.strip() for item in value.split(",") if item.strip()]


DEBUG = False

SECRET_KEY = os.environ["SECRET_KEY"]
ALLOWED_HOSTS = _split_list(os.environ["ALLOWED_HOSTS"])
CSRF_TRUSTED_ORIGINS = _split_list(os.environ["CSRF_TRUSTED_ORIGINS"])
OIDC_ISSUER = os.environ["OIDC_ISSUER"].strip()
OIDC_CLIENT_ID = os.environ["OIDC_CLIENT_ID"].strip()
OIDC_CLIENT_SECRET = os.environ["OIDC_CLIENT_SECRET"].strip()
_database = database_from_url(os.environ["DATABASE_URL"])
DATABASES = {
    "default": {
        **_database,
        "CONN_MAX_AGE": 60,
        # Neon closes connections when it goes to sleep, so test one before reusing it.
        "CONN_HEALTH_CHECKS": True,
        # The database is reached over the internet. "verify-full" encrypts the
        # connection and also checks that it's really our database answering,
        # using certifi's list of trusted certificate authorities.
        # Added to the options from config/database.py, which mustn't be lost.
        "OPTIONS": {
            **_database["OPTIONS"],
            "sslmode": "verify-full",
            "sslrootcert": certifi.where(),
        },
    }
}

SECURE_CSP = content_security_policy(OIDC_ISSUER)

# WhiteNoise serves CSS and JavaScript files straight from Django. The Dockerfile
# collects them into STATIC_ROOT. Each file's name includes a code made from its
# contents, so browsers can keep it forever and still notice a new version.
STATIC_ROOT = BASE_DIR / "staticfiles"  # noqa: F405
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}
MIDDLEWARE.insert(  # noqa: F405
    MIDDLEWARE.index("django.middleware.security.SecurityMiddleware") + 1,  # noqa: F405
    "whitenoise.middleware.WhiteNoiseMiddleware",
)

# Print warnings and errors, which is where the host collects logs from. Without
# this, Django prints nothing in production, not even crashes. The formatter
# removes the rows that database errors quote (see config/logs.py).
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"private": {"()": "config.logs.PrivateTextFormatter"}},
    "handlers": {"console": {"class": "logging.StreamHandler", "formatter": "private"}},
    "root": {"handlers": ["console"], "level": "WARNING"},
    "loggers": {
        "django": {"handlers": [], "level": "WARNING"},
        # Skips "page not found" and similar, because those lines include the
        # address, which could be an invite link.
        "django.request": {"level": "ERROR"},
    },
}

# HTTPS only. The host's proxy handles HTTPS and passes requests on over HTTP, so
# Django reads this header to learn how the visitor connected. That's only safe
# if the proxy overwrites whatever a visitor sends. Azure Container Apps does.
# Check this again before moving to another host.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = True

# HSTS: browsers remember to use only HTTPS here, for this many seconds. It can't
# be undone early, so it started at an hour and became a year once HTTPS worked
# on the real address (task 1.8f). It covers this site only: Django leaves out
# includeSubDomains and preload unless asked.
SECURE_HSTS_SECONDS = 365 * 24 * 60 * 60

# Cookies are sent only over HTTPS. Browsers also refuse a "__Host-" cookie that
# was set by another subdomain, so a neighbouring site can't plant one here.
SESSION_COOKIE_SECURE = True
SESSION_COOKIE_NAME = "__Host-sessionid"
CSRF_COOKIE_SECURE = True
CSRF_COOKIE_NAME = "__Host-csrftoken"

# These two warnings ask for HSTS to cover every subdomain, and for the domain to
# be built into browsers as HTTPS-only. Both could break other sites on the same
# domain, so they stay off by decision (owner, 2026-12-16, task 1.8f).
SILENCED_SYSTEM_CHECKS = ["security.W005", "security.W021"]

# Nothing sends email yet (task 5.10). With no mailer, trying to is an error
# instead of a message that quietly disappears. W001 warns about exactly that.
MAILERS = {}
SILENCED_SYSTEM_CHECKS += ["mail.W001"]
