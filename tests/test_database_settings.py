"""Development and tests must never connect to a database that isn't local."""

import os
import subprocess
import sys

import pytest
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.db import connection

from config.database import database_from_url, local_database_from_env


@pytest.mark.parametrize("host", ["localhost", "127.0.0.1", "[::1]"])
def test_local_database_is_accepted(monkeypatch, host):
    monkeypatch.setenv("DATABASE_URL", f"postgres://user:pass@{host}:5433/name")
    assert local_database_from_env()["NAME"] == "name"


@pytest.mark.parametrize(
    "host", ["db.example.com", "localhost.example.com", "localhost@db.example.com", "10.0.0.5"]
)
def test_remote_database_is_refused(monkeypatch, host):
    monkeypatch.setenv("DATABASE_URL", f"postgres://user:pass@{host}/name")
    with pytest.raises(ImproperlyConfigured, match="on this computer"):
        local_database_from_env()


def test_missing_address_says_what_to_do(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with pytest.raises(ImproperlyConfigured, match=".env.example"):
        local_database_from_env()


def test_errors_never_show_the_password():
    # An unescaped "/" makes Python read part of the password as the port.
    with pytest.raises(ImproperlyConfigured) as error:
        database_from_url("postgres://user:hunter/two@localhost/name")
    assert "hunter" not in str(error.value)


@pytest.mark.django_db
def test_values_are_sent_separately_from_the_sql():
    # Postgres logs the SQL of a failed statement, so manuscript text mustn't be in it.
    with connection.cursor() as cursor:
        cursor.execute("SELECT current_query(), %s::text", ["violet otters"])
        sql, value = cursor.fetchone()
    assert value == "violet otters"
    assert "violet otters" not in sql


def test_production_sends_values_separately_and_still_checks_the_certificate():
    script = """
import django
django.setup()
from django.db import connection
options = connection.settings_dict["OPTIONS"]
cursor = connection.get_connection_params()["cursor_factory"]
print(cursor.__name__, options["sslmode"], bool(options["sslrootcert"]))
"""
    production = {
        "DJANGO_SETTINGS_MODULE": "config.settings.production",
        "SECRET_KEY": "invented-for-this-test",
        "ALLOWED_HOSTS": "books.example.com",
        "CSRF_TRUSTED_ORIGINS": "https://books.example.com",
        "DATABASE_URL": "postgres://user:pass@db.example.com/name",
        "OIDC_ISSUER": "https://login.example.com/",
        "OIDC_CLIENT_ID": "test-client",
        "OIDC_CLIENT_SECRET": "test-only-secret",
    }
    result = subprocess.run(  # noqa: S603
        [sys.executable, "-c", script],
        cwd=settings.BASE_DIR,
        env={**os.environ, **production},
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.split() == ["ServerBindingCursor", "verify-full", "True"]
