"""The migrate_for_deploy command, which the deploy's migration job runs.

It must never stop to ask a question: the job runs in a container with no
keyboard, so a question would crash it and stop the deploy.
"""

from unittest import mock

import pytest
from django.core.management import call_command

pytestmark = pytest.mark.django_db


def test_runs_migrate_without_questions():
    target = "accounts.management.commands.migrate_for_deploy.call_command"
    with mock.patch(target) as migrate:
        call_command("migrate_for_deploy")
    migrate.assert_called_once()
    assert migrate.call_args.args == ("migrate",)
    assert migrate.call_args.kwargs["interactive"] is False


def test_completes_on_an_up_to_date_database_without_reading_input(monkeypatch):
    def no_keyboard(*args, **kwargs):
        raise AssertionError("migrate_for_deploy asked a question")

    monkeypatch.setattr("builtins.input", no_keyboard)
    call_command("migrate_for_deploy", verbosity=0)
