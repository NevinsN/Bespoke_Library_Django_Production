# Bespoke Library

A private beta-reading platform for novelists, built with Django and React. It's at an early stage: you can sign in, but there are no library pages yet. The plan is in [docs/LAUNCH_ROADMAP.md](docs/LAUNCH_ROADMAP.md).

## Run it on your computer

You need [Git](https://git-scm.com/), [Docker Desktop](https://www.docker.com/products/docker-desktop/) (running) and [uv](https://docs.astral.sh/uv/getting-started/installation/). uv installs the right Python version and packages for you.

If `uv` isn't recognized but you installed it with pip, use `python -m uv` wherever you see `uv` below.

**First time only**

```
git clone https://github.com/NevinsN/Bespoke_Library_Django_Production.git
cd Bespoke_Library_Django_Production
cp .env.example .env
uv sync
```

**Each time**

```
docker compose up -d --wait
uv run python manage.py migrate
uv run python manage.py runserver
```

Open <http://localhost:8000>. You should see the Bespoke Library home page. Press Ctrl+C to stop the site.

`migrate` creates or updates the database tables, and does nothing if they're already up to date.

To sign in, first follow [docs/SIGN_IN_SETUP.md](docs/SIGN_IN_SETUP.md). Nobody has a password on this site, so Django's `createsuperuser` command doesn't work here. Sign in, then make yourself an admin (which opens `/admin/`) or author:

```
uv run python manage.py set_role <username> --admin --author
```

`--no-admin` and `--no-author` take it away again.

The live database is backed up every night. Setting that up, and restoring a backup to your own database, is in [docs/BACKUP_SETUP.md](docs/BACKUP_SETUP.md).

## Check that everything works

With the database running:

| Command | Checks |
|---|---|
| `uv run python manage.py migrate --check` | Django can reach the database, and its tables are up to date. No output means yes. |
| `uv run pytest` | The automated tests, in a temporary database that's deleted afterwards |
| `uv run ruff check .` | Code style and common mistakes |
| `uv run ruff format .` | Fixes the code's layout |

GitHub runs the tests and style checks on every pull request. It also looks for missing migrations and for packages with known vulnerabilities, and builds the container. See [.github/workflows/checks.yml](.github/workflows/checks.yml).

## The local database

Postgres 18 runs in Docker on port 5433 and accepts connections only from your computer. Development and test settings refuse to start if `DATABASE_URL` points anywhere else, so you can't reach a live database by accident.

| Command | What it does |
|---|---|
| `docker compose stop` | Stops the database and keeps its data |
| `docker compose logs db` | Shows its messages, if it won't start |
| `docker compose down -v` | **Deletes the local database** so you can start fresh |

## The container

The live site runs from a container image, built by the [Dockerfile](Dockerfile). To build it and check that it works with production settings (on Windows, use Git Bash for the second command):

```
docker build --tag bespoke-library:check .
bash scripts/check-container.sh bespoke-library:check
```

The image includes only the folders listed in [.dockerignore](.dockerignore), so add new Django apps there.
