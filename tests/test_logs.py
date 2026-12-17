"""Database errors quote the row they refused. The live logs mustn't."""

import logging
import os
import subprocess
import sys

import pytest
from django.conf import settings
from django.db import IntegrityError, transaction

from accounts.models import User
from config.logs import PrivateTextFormatter
from library.models import Chapter, ChapterRevision, Draft, Manuscript, Series


def logged(error, message="Failed"):
    info = (type(error), error, error.__traceback__)
    record = logging.LogRecord("test", logging.ERROR, __file__, 1, message, None, info)
    return PrivateTextFormatter().format(record)


@pytest.mark.django_db
def test_a_refused_revision_is_logged_without_its_text():
    user = User.objects.create_user("Wren")
    series = Series.objects.create(owner=user, name="Nightfall")
    book = Manuscript.objects.create(series=series, owner=user, title="Book", pen_name="W")
    draft = Draft.objects.create(manuscript=book, name="First")
    chapter = Chapter.objects.create(draft=draft, title="One", position=1)
    text = "Violet fog\nOtters sang"
    with pytest.raises(IntegrityError) as caught, transaction.atomic():
        ChapterRevision.objects.create(chapter=chapter, number=0, markdown=text, created_by=user)
    # Without the formatter, the text really would be in the log.
    assert "Violet fog" in str(caught.value)

    output = logged(caught.value)
    assert "Violet fog" not in output
    assert "Otters sang" not in output
    # What's needed for debugging stays, for both the original and the wrapped error.
    assert output.count("revision_number_starts_at_1") == 2
    assert "Traceback" in output


def test_an_error_put_into_the_message_is_cleaned_too():
    record = logging.LogRecord(
        "test", logging.ERROR, __file__, 1, "Failed: %r", (ValueError("no\nDETAIL: secret"),), None
    )
    assert "secret" not in PrivateTextFormatter().format(record)


def test_other_errors_are_logged_in_full():
    assert "ValueError: an ordinary problem" in logged(ValueError("an ordinary problem"))


def test_production_logs_use_the_formatter():
    script = """
import django, logging
django.setup()
try:
    raise ValueError("refused\\nDETAIL:  Failing row contains (secret words).")
except ValueError:
    logging.getLogger("django.request").exception("Internal Server Error")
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
    assert "refused" in result.stderr
    assert "secret words" not in result.stderr.split("ValueError: refused")[-1]
