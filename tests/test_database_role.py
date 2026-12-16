"""The check_database_role command, which proves the app's database user is limited.

The local test database's user is a superuser, so these tests make temporary
roles and switch to them with SET ROLE. The test's transaction is rolled back
afterwards, which removes the roles too.
"""

import pytest
from django.core.management import CommandError, call_command
from django.db import connection

pytestmark = pytest.mark.django_db


def run_as(role, grants):
    with connection.cursor() as cursor:
        cursor.execute(f"CREATE ROLE {role} NOLOGIN")
        for grant in grants:
            cursor.execute(grant.format(role=role))
        cursor.execute(f"SET ROLE {role}")


@pytest.fixture(autouse=True)
def back_to_own_role():
    yield
    with connection.cursor() as cursor:
        cursor.execute("RESET ROLE")


def test_passes_for_a_role_that_can_only_change_rows(capsys):
    run_as(
        "test_app_role",
        [
            "GRANT USAGE ON SCHEMA public TO {role}",
            "GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO {role}",
        ],
    )
    call_command("check_database_role")
    output = capsys.readouterr().out
    assert "ok: test_app_role can read tables" in output
    assert "can't create, change, empty or delete tables" in output


def test_fails_for_a_role_that_can_create_tables():
    run_as(
        "test_app_role",
        [
            "GRANT USAGE, CREATE ON SCHEMA public TO {role}",
            "GRANT SELECT ON django_migrations TO {role}",
        ],
    )
    with pytest.raises(CommandError, match="can create a table"):
        call_command("check_database_role")


def test_fails_for_a_role_that_can_empty_tables():
    run_as(
        "test_app_role",
        [
            "GRANT USAGE ON SCHEMA public TO {role}",
            "GRANT SELECT, TRUNCATE ON django_migrations TO {role}",
        ],
    )
    with pytest.raises(CommandError, match="can empty a table"):
        call_command("check_database_role")


def test_fails_for_the_tables_owner():
    run_as("test_owner_role", ["GRANT USAGE ON SCHEMA public TO {role}"])
    with connection.cursor() as cursor:
        cursor.execute("RESET ROLE")
        cursor.execute("ALTER TABLE django_migrations OWNER TO test_owner_role")
        cursor.execute("SET ROLE test_owner_role")
    with pytest.raises(CommandError, match="can change a table, empty a table, delete a table"):
        call_command("check_database_role")


def test_fails_for_a_superuser():
    with pytest.raises(CommandError, match="is a superuser"):
        call_command("check_database_role")


def test_keeps_nothing_it_tried():
    run_as("test_app_role", ["GRANT USAGE, CREATE ON SCHEMA public TO {role}"])
    with connection.cursor() as cursor:
        cursor.execute("RESET ROLE")
        cursor.execute("GRANT ALL ON django_migrations TO test_app_role")
        cursor.execute("SET ROLE test_app_role")
    with pytest.raises(CommandError):
        call_command("check_database_role")
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT to_regclass('check_database_role'), to_regclass('django_migrations')"
        )
        assert cursor.fetchone() == (None, "django_migrations")
        cursor.execute("SELECT count(*) FROM django_migrations")
        assert cursor.fetchone()[0] > 0


def test_read_only_passes_for_a_role_that_can_only_read(capsys):
    run_as(
        "test_backup_role",
        [
            "GRANT USAGE ON SCHEMA public TO {role}",
            "GRANT SELECT ON ALL TABLES IN SCHEMA public TO {role}",
        ],
    )
    call_command("check_database_role", "--read-only")
    assert "ok: test_backup_role can't add, change or delete rows" in capsys.readouterr().out


def test_read_only_fails_for_a_role_that_can_change_rows():
    run_as(
        "test_app_role",
        [
            "GRANT USAGE ON SCHEMA public TO {role}",
            "GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO {role}",
        ],
    )
    with pytest.raises(CommandError, match="can add rows, change rows, delete rows"):
        call_command("check_database_role", "--read-only")
