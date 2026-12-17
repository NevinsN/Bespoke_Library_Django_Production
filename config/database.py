"""Turns a DATABASE_URL into Django's database settings.

Error messages never include the address, because it contains the password.
"""

import os
from urllib.parse import unquote, urlsplit

from django.core.exceptions import ImproperlyConfigured

LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}


def database_from_url(url):
    """Turn a postgres:// address into Django's database settings."""
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError:
        # "from None" hides the original error, which can quote the password.
        raise ImproperlyConfigured(
            "DATABASE_URL isn't a valid address. Special characters in the password "
            "must be percent-encoded."
        ) from None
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
        "PORT": str(port or ""),
        # Send values separately from the SQL. Postgres logs the SQL of a failed
        # statement in full, and would otherwise log whole chapters with it.
        # Every environment uses this, because it changes how some queries behave:
        # one that groups by an expression containing a value can fail (Django #34255).
        "OPTIONS": {"server_side_binding": True},
    }


def local_database_from_env():
    """Read DATABASE_URL for development and tests, refusing any non-local database."""
    url = os.environ.get("DATABASE_URL", "").strip()
    if not url:
        raise ImproperlyConfigured("DATABASE_URL is missing. Copy .env.example to .env.")
    database = database_from_url(url)
    if database["HOST"] not in LOCAL_HOSTS:
        raise ImproperlyConfigured(
            "Development and test settings only connect to a database on this computer, "
            "and DATABASE_URL points somewhere else."
        )
    return database
