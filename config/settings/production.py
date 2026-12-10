"""Settings for the live site. ``wsgi.py`` and ``asgi.py`` use these by default.

Every value that differs between installs, or is secret, comes from an
environment variable. If any required one is missing, the app stops at once
with a message listing all of them, instead of starting half-configured.
The full list is in "Reference: settings and secrets" in docs/LAUNCH_ROADMAP.md.
"""

import os
from urllib.parse import unquote, urlsplit

from django.core.exceptions import ImproperlyConfigured

from .base import *  # noqa: F403

REQUIRED_SETTINGS = [
    "SECRET_KEY",
    "ALLOWED_HOSTS",
    "CSRF_TRUSTED_ORIGINS",
    "DATABASE_URL",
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


def _database_from_url(url):
    """Turn a postgres:// address into Django's database settings.

    Error messages never include the address, because it contains the password.
    """
    parts = urlsplit(url)
    if parts.scheme not in ("postgres", "postgresql"):
        raise ImproperlyConfigured("DATABASE_URL must start with postgres:// or postgresql://.")
    if not parts.hostname or not parts.path.strip("/"):
        raise ImproperlyConfigured("DATABASE_URL must include a host and a database name.")
    return {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": unquote(parts.path.lstrip("/")),
        "USER": unquote(parts.username or ""),
        "PASSWORD": unquote(parts.password or ""),
        "HOST": parts.hostname,
        "PORT": str(parts.port or ""),
        "CONN_MAX_AGE": 60,
        # The database is reached over the internet, so always use TLS.
        "OPTIONS": {"sslmode": "require"},
    }


DEBUG = False

SECRET_KEY = os.environ["SECRET_KEY"]
ALLOWED_HOSTS = _split_list(os.environ["ALLOWED_HOSTS"])
CSRF_TRUSTED_ORIGINS = _split_list(os.environ["CSRF_TRUSTED_ORIGINS"])
DATABASES = {"default": _database_from_url(os.environ["DATABASE_URL"])}
