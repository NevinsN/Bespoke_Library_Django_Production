"""Settings shared by every environment.

Each environment has its own module that starts with ``from .base import *``
and then adds or overrides what it needs:

- ``development``: your own PC (used by ``manage.py``)
- ``test``: the automated tests
- ``production``: the live site (used by ``wsgi.py`` and ``asgi.py``)

Nothing secret belongs in this file. Secrets come from environment variables,
read in ``production.py``.
"""

from pathlib import Path

# The repo's root folder: config/settings/base.py -> three levels up.
BASE_DIR = Path(__file__).resolve().parent.parent.parent

INSTALLED_APPS = [
    "config.apps.BespokeAdminConfig",  # django.contrib.admin, with our sign-in
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "accounts",
    "library",
    "access",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    # Sends SECURE_CSP, which each environment sets using config/csp.py.
    "django.middleware.csp.ContentSecurityPolicyMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    # Every page needs a sign-in unless its view has @login_not_required.
    # tests/test_private_by_default.py lists the pages allowed to be public.
    "django.contrib.auth.middleware.LoginRequiredMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "accounts.middleware.SuspendedUserMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.template.context_processors.csp",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# Every model gets a 64-bit integer ID unless it says otherwise. Models whose
# IDs appear in URLs use UUIDs instead (see the roadmap's data model).
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Our own user model, instead of Django's, which has an email and a password.
AUTH_USER_MODEL = "accounts.User"

# Replaces Django's default, which signs people in with a password.
AUTHENTICATION_BACKENDS = ["accounts.backends.SessionBackend"]

# Where Django sends people who need to sign in.
LOGIN_URL = "sign_in"

# For Django REST Framework, which arrives with the first React screen. It skips
# LoginRequiredMiddleware and does its own checks, and allows everyone by default.
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["rest_framework.authentication.SessionAuthentication"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
}

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"

# Email is printed to the console until notifications are built (task 5.10).
MAILERS = {
    "default": {
        "BACKEND": "django.core.mail.backends.console.EmailBackend",
    },
}
