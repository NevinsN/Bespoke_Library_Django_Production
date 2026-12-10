"""Settings for the automated tests.

Run tests with ``DJANGO_SETTINGS_MODULE=config.settings.test``. Task 1.2
switches the tests to Postgres, so they match production.
"""

from .base import *  # noqa: F403

DEBUG = False

SECRET_KEY = "test-only-key-not-secret"  # noqa: S105

ALLOWED_HOSTS = ["testserver"]

# Django's test runner keeps an SQLite test database in memory.
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
    }
}
