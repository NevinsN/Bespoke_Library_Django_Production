"""Development and tests must never connect to a database that isn't local."""

import pytest
from django.core.exceptions import ImproperlyConfigured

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
