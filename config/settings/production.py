"""Settings for the live site. ``wsgi.py`` and ``asgi.py`` use these by default.

Every value that differs between installs, or is secret, comes from an
environment variable. If any required one is missing, the app stops at once
with a message listing all of them, instead of starting half-configured.
The full list is in "Reference: settings and secrets" in docs/LAUNCH_ROADMAP.md.
"""

import os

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
DATABASES = {
    "default": {
        **database_from_url(os.environ["DATABASE_URL"]),
        "CONN_MAX_AGE": 60,
        # The database is reached over the internet, so always use TLS.
        "OPTIONS": {"sslmode": "require"},
    }
}

SECURE_CSP = content_security_policy(OIDC_ISSUER)

# HTTPS only. The host's proxy handles HTTPS and passes requests on over HTTP, so
# Django reads this header to learn how the visitor connected. That's only safe
# if the proxy overwrites whatever a visitor sends. Azure Container Apps does.
# Check this again before moving to another host.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = True

# HSTS: browsers remember to use only HTTPS here, for this many seconds. It can't
# be undone early, so it starts at an hour. Task 1.8 raises it to a year.
SECURE_HSTS_SECONDS = 60 * 60

# Cookies are sent only over HTTPS. Browsers also refuse a "__Host-" cookie that
# was set by another subdomain, so a neighbouring site can't plant one here.
SESSION_COOKIE_SECURE = True
SESSION_COOKIE_NAME = "__Host-sessionid"
CSRF_COOKIE_SECURE = True
CSRF_COOKIE_NAME = "__Host-csrftoken"

# These two warnings ask for HSTS to cover every subdomain, and for the domain to
# be built into browsers as HTTPS-only. Both could break other sites on the same
# domain, so they stay off until the domain is chosen (task 1.8).
SILENCED_SYSTEM_CHECKS = ["security.W005", "security.W021"]

# Nothing sends email yet (task 5.10). With no mailer, trying to is an error
# instead of a message that quietly disappears. W001 warns about exactly that.
MAILERS = {}
SILENCED_SYSTEM_CHECKS += ["mail.W001"]
