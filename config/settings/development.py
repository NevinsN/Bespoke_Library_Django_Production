"""Settings for running the app on your own PC. ``manage.py`` uses these by default."""

import os

from dotenv import load_dotenv

from config.csp import content_security_policy
from config.database import local_database_from_env

from .base import *  # noqa: F403

DEBUG = True

# Not a secret: this key is only ever used on your own PC, and production
# refuses to start without its own key.
SECRET_KEY = "development-only-key-not-secret"  # noqa: S105

ALLOWED_HOSTS = ["localhost", "127.0.0.1", "[::1]"]

# Read .env if there is one. Real environment variables take priority over it.
load_dotenv(BASE_DIR / ".env")  # noqa: F405

# Postgres in Docker. This stops with an error if the database isn't local.
DATABASES = {"default": local_database_from_env()}

# The development application in Auth0. The site runs without these, but nobody
# can sign in. See docs/SIGN_IN_SETUP.md.
OIDC_ISSUER = os.environ.get("OIDC_ISSUER", "").strip()
OIDC_CLIENT_ID = os.environ.get("OIDC_CLIENT_ID", "").strip()
OIDC_CLIENT_SECRET = os.environ.get("OIDC_CLIENT_SECRET", "").strip()

SECURE_CSP = content_security_policy(OIDC_ISSUER)
