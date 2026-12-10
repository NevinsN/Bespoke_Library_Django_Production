"""Settings for running the app on your own PC. ``manage.py`` uses these by default."""

from .base import *  # noqa: F403

DEBUG = True

# Not a secret: this key is only ever used on your own PC, and production
# refuses to start without its own key.
SECRET_KEY = "development-only-key-not-secret"  # noqa: S105

ALLOWED_HOSTS = ["localhost", "127.0.0.1", "[::1]"]

# A local SQLite file for now. Task 1.2 replaces this with Postgres in Docker.
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",  # noqa: F405
    }
}
