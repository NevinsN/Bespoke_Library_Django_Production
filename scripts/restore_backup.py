"""Restore an encrypted backup into the local database (roadmap 1.9).

This REPLACES everything in the local database from docker-compose.yml with the
backup. It never touches Neon. The decrypted data goes straight from age into
pg_restore, so it's never written to disk.

You need:
  - age on PATH (winget install FiloSottile.age, from your own terminal)
  - the local database running: docker compose up -d --wait
  - a backup file (bespoke-....dump.age), downloaded from the R2 bucket
  - the age private key file, which only you hold. Keep it off this repo's folder.

Usage, from the repo folder:
  python scripts/restore_backup.py BACKUP_FILE PRIVATE_KEY_FILE

Then start the site (uv run python manage.py runserver) and sign in. The development
Auth0 application is in the same tenant as the live one, so your live account
signs in to the restored copy.
"""

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

# From docker-compose.yml. These are local-only and not secret.
SERVICE = "db"
USER = "bespoke"
DATABASE = "bespoke"

# Every pg_dump custom-format file starts with these bytes.
PG_DUMP_MAGIC = b"PGDMP"


# The commands below are fixed; only file paths you give are passed to them.
DOCKER = shutil.which("docker") or "docker"


def compose(*args, **kwargs):
    return subprocess.run([DOCKER, "compose", *args], cwd=REPO, **kwargs)  # noqa: S603


def psql(sql):
    """Run sql in the maintenance database, so DATABASE itself can be replaced."""
    compose(
        "exec", "-T", SERVICE, "psql", "--quiet", "--username", USER,
        "--dbname", "postgres", "--set", "ON_ERROR_STOP=1", "--command", sql,
        check=True,
    )  # fmt: skip


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("backup", type=Path, help="the .dump.age file")
    parser.add_argument("key", type=Path, help="the age private key file")
    parser.add_argument("--yes", action="store_true", help="don't ask before replacing")
    args = parser.parse_args()

    for path in (args.backup, args.key):
        if not path.is_file():
            sys.exit(f"Not found: {path}")
    age = shutil.which("age")
    if not age:
        sys.exit("age isn't on PATH. From your own terminal: winget install FiloSottile.age")
    if compose("exec", "-T", SERVICE, "pg_isready", "-q", capture_output=True).returncode:
        sys.exit("The local database isn't running. Start it: docker compose up -d --wait")

    # Start decrypting before anything is deleted: if the key is wrong, or the
    # file isn't a pg_dump backup, stop while the local database is untouched.
    decrypt = subprocess.Popen(  # noqa: S603
        [age, "--decrypt", "--identity", str(args.key), str(args.backup)],
        stdout=subprocess.PIPE,
    )
    header = decrypt.stdout.read(len(PG_DUMP_MAGIC))
    if header != PG_DUMP_MAGIC:
        decrypt.kill()
        decrypt.wait()
        sys.exit(
            "Couldn't decrypt the backup (see age's message above), or it isn't a pg_dump "
            "file. Nothing was changed."
        )

    if not args.yes:
        answer = input(f"This deletes everything in the local '{DATABASE}' database. Type yes: ")
        if answer.strip().lower() != "yes":
            decrypt.kill()
            sys.exit("Stopped. Nothing was changed.")

    psql(f"DROP DATABASE IF EXISTS {DATABASE} WITH (FORCE)")
    psql(f"CREATE DATABASE {DATABASE} OWNER {USER}")

    restore = subprocess.Popen(  # noqa: S603
        [
            DOCKER, "compose", "exec", "-T", SERVICE, "pg_restore",
            "--username", USER, "--dbname", DATABASE,
            # --clean drops the new database's empty public schema, which the dump recreates.
            "--clean", "--if-exists", "--no-owner", "--no-privileges", "--exit-on-error",
        ],
        cwd=REPO,
        stdin=subprocess.PIPE,
    )  # fmt: skip
    try:
        restore.stdin.write(header)
        shutil.copyfileobj(decrypt.stdout, restore.stdin)
    except BrokenPipeError:
        pass  # pg_restore stopped early; its exit code below says why.
    finally:
        restore.stdin.close()
    if decrypt.wait():
        sys.exit("age stopped partway through. The local database may be half restored.")
    if restore.wait():
        sys.exit("pg_restore failed; see above. The local database may be half restored.")

    compose(
        "exec", "-T", SERVICE, "psql", "--quiet", "--tuples-only", "--username", USER,
        "--dbname", DATABASE, "--command",
        "SELECT 'Restored: ' || count(*) || ' users' FROM accounts_user",
        check=True,
    )  # fmt: skip
    print("Next: uv run python manage.py migrate --check, then runserver, and sign in.")


if __name__ == "__main__":
    main()
