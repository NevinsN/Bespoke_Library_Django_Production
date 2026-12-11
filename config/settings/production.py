"""Settings for the live site. ``wsgi.py`` and ``asgi.py`` use these by default.

Every value that differs between installs, or is secret, comes from an
environment variable. If any required one is missing, the app stops at once
with a message listing all of them, instead of starting half-configured.
The full list is in "Reference: settings and secrets" in docs/LAUNCH_ROADMAP.md.
"""

import os

from django.core.exceptions import ImproperlyConfigured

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
