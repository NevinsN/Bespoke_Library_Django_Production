"""Settings for the automated tests.

``uv run pytest`` uses these (set in pyproject.toml).
"""

from dotenv import load_dotenv

from config.csp import content_security_policy
from config.database import local_database_from_env

from .base import *  # noqa: F403

DEBUG = False

SECRET_KEY = "test-only-key-not-secret"  # noqa: S105

ALLOWED_HOSTS = ["testserver"]

# Read .env if there is one. Real environment variables take priority over it.
load_dotenv(BASE_DIR / ".env")  # noqa: F405

# The same Postgres as development. Tests never touch your development data:
# Django creates a separate "test_bespoke" database and deletes it afterwards.
DATABASES = {"default": local_database_from_env()}

# An invented login provider. tests/test_sign_in.py plays its part.
OIDC_ISSUER = "https://login.example.com/"
OIDC_CLIENT_ID = "test-client"
OIDC_CLIENT_SECRET = "test-only-secret"  # noqa: S105

SECURE_CSP = content_security_policy(OIDC_ISSUER)
