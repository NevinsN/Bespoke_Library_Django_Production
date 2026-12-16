import json
import os
import re
import subprocess
import sys

import pytest
from django.conf import settings

from accounts.models import User
from config.csp import content_security_policy


def policy(reply):
    """Turn the header into {"script-src": ["'self'"], ...}."""
    parts = [part.split() for part in reply["Content-Security-Policy"].split("; ")]
    return {name: values for name, *values in parts}


@pytest.mark.django_db
@pytest.mark.parametrize("address", ["/", "/no-such-page/", "/admin/", "/sign-in/callback/"])
def test_every_kind_of_page_sends_the_protections(client, address):
    reply = client.get(address)
    rules = policy(reply)
    assert rules["script-src"] == ["'self'"]
    assert rules["default-src"] == ["'self'"]
    assert rules["frame-ancestors"] == ["'none'"]
    assert "unsafe" not in reply["Content-Security-Policy"]
    assert reply["X-Frame-Options"] == "DENY"
    assert reply["X-Content-Type-Options"] == "nosniff"
    assert reply["Referrer-Policy"] == "same-origin"


@pytest.mark.django_db
def test_sign_out_may_redirect_to_the_login_provider_only(client):
    assert policy(client.get("/"))["form-action"] == ["'self'", "https://login.example.com"]
    assert content_security_policy("")["form-action"] == ["'self'"]


@pytest.mark.django_db
def test_the_admins_styles_carry_the_one_time_code(client):
    client.force_login(User.objects.create_user("Wren", is_staff=True))
    reply = client.get("/admin/auth/group/")
    codes = set(re.findall(r'nonce="([^"]+)"', reply.content.decode()))
    assert len(codes) == 1
    assert f"'nonce-{codes.pop()}'" in policy(reply)["style-src"]


def test_our_templates_have_no_inline_or_outside_code():
    for template in (settings.BASE_DIR / "templates").rglob("*.html"):
        text = template.read_text(encoding="utf-8")
        bad = re.findall(
            r"<script(?![^>]*\ssrc=)|<style|\sstyle=|\son\w+=|javascript:|(?:src|href)=\"(?:https?:)?//",
            text,
        )
        assert not bad, f"{template.name}: {bad}"


# Production settings are read once, at startup, so these tests start a new Python.

PRODUCTION = {
    "DJANGO_SETTINGS_MODULE": "config.settings.production",
    "SECRET_KEY": "invented-for-this-test-" + "abcdefghijklmnopqrstuvwxyz0123456789",
    "ALLOWED_HOSTS": "books.example.com",
    "CSRF_TRUSTED_ORIGINS": "https://books.example.com",
    "DATABASE_URL": "postgres://user:pass@db.example.com/name",
    "OIDC_ISSUER": "https://login.example.com/",
    "OIDC_CLIENT_ID": "test-client",
    "OIDC_CLIENT_SECRET": "test-only-secret",
}


def run_in_production(*arguments):
    return subprocess.run(  # noqa: S603
        [sys.executable, *arguments],
        cwd=settings.BASE_DIR,
        env={**os.environ, **PRODUCTION},
        capture_output=True,
        text=True,
    )


def test_the_deployment_check_is_clean():
    result = run_in_production("manage.py", "check", "--deploy", "--fail-level", "WARNING")
    assert result.returncode == 0, result.stderr


def test_production_uses_https_and_secure_cookies():
    script = """
import django, json
django.setup()
from django.conf import settings
from django.test import Client
def ask(**headers):
    return Client().get("/", headers={"host": "books.example.com", **headers})
http, https = ask(), ask(**{"x-forwarded-proto": "https"})
print(json.dumps({
    "http": [http.status_code, http["Location"]],
    "https": https.status_code,
    "hsts": https["Strict-Transport-Security"],
    "cookies": [
        [settings.SESSION_COOKIE_NAME, settings.SESSION_COOKIE_SECURE,
         settings.SESSION_COOKIE_HTTPONLY, settings.SESSION_COOKIE_SAMESITE],
        [settings.CSRF_COOKIE_NAME, settings.CSRF_COOKIE_SECURE],
    ],
}))
"""
    result = run_in_production("-c", script)
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout) == {
        "http": [301, "https://books.example.com/"],
        "https": 200,
        "hsts": "max-age=31536000",
        "cookies": [["__Host-sessionid", True, True, "Lax"], ["__Host-csrftoken", True]],
    }
