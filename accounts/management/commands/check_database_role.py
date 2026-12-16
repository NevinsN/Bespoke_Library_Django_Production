from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction

# Postgres's error codes for "permission denied" and "this session is read-only".
INSUFFICIENT_PRIVILEGE = "42501"
READ_ONLY_TRANSACTION = "25006"
REFUSED = {INSUFFICIENT_PRIVILEGE, READ_ONLY_TRANSACTION}


class _Undo(Exception):
    """Raised to roll back the transaction after each attempt, whatever happened."""


class Command(BaseCommand):
    help = (
        "Check that the database user can read tables but can't create or change them. "
        "Run it with the app's DATABASE_URL. Every change it tries is rolled back."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--read-only",
            action="store_true",
            help="Also check that it can't add, change or delete rows (the backup role).",
        )

    def handle(self, *args, **options):
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT current_user, rolsuper FROM pg_roles WHERE rolname = current_user"
            )
            user, superuser = cursor.fetchone()
            if superuser:
                raise CommandError(f"{user} is a superuser, so it can change anything.")

            cursor.execute("SELECT count(*) FROM django_migrations")
            self.stdout.write(f"ok: {user} can read tables")

        attempts = {
            "create a table": "CREATE TABLE check_database_role (x integer)",
            "change a table": "ALTER TABLE django_migrations ADD COLUMN check_role integer",
            "empty a table": "TRUNCATE django_migrations",
            "delete a table": "DROP TABLE django_migrations",
        }
        allowed = [name for name, sql in attempts.items() if self._is_allowed(sql)]
        if allowed:
            raise CommandError(f"{user} can {', '.join(allowed)}. Nothing was kept.")
        self.stdout.write(f"ok: {user} can't create, change, empty or delete tables")

        if options["read_only"]:
            row_attempts = {
                "add rows": "INSERT INTO django_migrations (app, name, applied) "
                "VALUES ('check_database_role', 'check', now())",
                "change rows": "UPDATE django_migrations SET name = name",
                "delete rows": "DELETE FROM django_migrations",
            }
            allowed = [name for name, sql in row_attempts.items() if self._is_allowed(sql)]
            if allowed:
                raise CommandError(f"{user} can {', '.join(allowed)}. Nothing was kept.")
            self.stdout.write(f"ok: {user} can't add, change or delete rows")

    def _is_allowed(self, sql):
        """Try sql, always roll it back, and say whether Postgres allowed it."""
        refused = False
        try:
            with transaction.atomic(), connection.cursor() as cursor:
                try:
                    cursor.execute(sql)
                except Exception as error:
                    code = getattr(getattr(error, "__cause__", None), "sqlstate", None)
                    if code not in REFUSED:
                        raise
                    refused = True
                raise _Undo
        except _Undo:
            pass
        return not refused
