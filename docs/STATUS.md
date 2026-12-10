# Current status

Claude keeps this file up to date. It describes **now**; the plan is in [LAUNCH_ROADMAP.md](LAUNCH_ROADMAP.md).

**Last updated:** 2026-12-10

## Now

- **Phase:** 1, A secure skeleton, live on Azure. Exit gate 0 passed on 2026-12-10.
- **Phase 0 summary:** all tasks closed. 0.3 (database backups) was dropped by the user's decision; see the roadmap's change log. 0.4 was checked from outside (old site and API don't answer) plus the user's dashboard checks. Gate check: the new repo's history has only its own commits, and `legacy-flask` is on the old repo's GitHub.
- **Done in Phase 1:** 1.1. Checked 2026-12-10: `runserver` served Django's "install worked" page (HTTP 200); `manage.py check` passes for development, test and production (with fake values); production stops with a message naming every missing variable; `ruff check` passes.
- **In progress:** nothing. 1.1 is committed and pushed on branch `1.1-start-project`, not yet merged into `main`.
- **Branch:** `1.1-start-project`.

## What exists

- `uv` manages Python 3.12 and dependencies (`pyproject.toml`, `uv.lock`). Run things with `uv run ...`; on this PC `uv` is installed as a Python module, so use `python -m uv run ...` if `uv` isn't on PATH.
- Packages: Django 6.1, `psycopg` 3 (added early so production settings load), `ruff` (dev only, with security checks on).
- `config/settings/`: `base`, `development` (default for `manage.py`, SQLite for now), `test`, `production` (default for `wsgi.py` and `asgi.py`).
- **No migrations have been run, on purpose.** The custom user model (1.3) must exist first.
- `check --deploy` still warns about HSTS, the HTTPS redirect and secure cookies. Those are task 1.6.

## Next step

**Task 1.2: local development.** Read roadmap 1.2. Docker 29.8 is installed.
- `docker-compose.yml` with Postgres on Neon's current major version (check Neon's docs for it). Point development and test settings at it, and drop SQLite.
- Commit `.env.example` with fake values. Development settings must refuse a database that looks like production (for example, any host that isn't local).
- Write a README for this app (there's none yet) that gets a fresh clone running.
- **Still no `migrate`** until 1.3. Check 1.2 with `manage.py check --database default` instead.
- **Done when:** a fresh clone runs by following the README.

## Waiting on the user

- [ ] Merge `1.1-start-project` into `main` (a pull request on GitHub, or ask Claude to merge locally), or keep building 1.2 on top of it

## Watch for

- **When the Oracle instance is restarted** for the user's other projects, the old API may start with it. Before or right after restarting, disable the old API's services so they can't start on boot. The old custom domains are gone, but the server's IP would still expose the old app.
- Why Oracle stopped is still unknown, and the user has lost dashboard access for now. Find out before choosing Oracle as the fallback host.

## Outside the repo

| Thing | State | How we know |
|---|---|---|
| Old repo | Private, no forks | Checked with no login; forks reported by user, 2026-12-10 |
| Flask snapshot repo | Public, one commit | Checked with no login, 2026-12-10 |
| This repo on GitHub | Public; secret scanning and push protection on | Settings reported by user, 2026-12-10 |
| Old API | Doesn't answer; its custom domain has no DNS record. The Oracle instance exists but is stopped; it also ran other projects | DNS checked 2026-12-10; Oracle reported by user |
| Render | All apps suspended by the user | User, 2026-12-10 |
| Railway | Nothing there; the trial expired | User, 2026-12-10 |
| Old frontend (Azure Static Web Apps) | Not loading: custom domain has no DNS record, default address returns 404 | Checked 2026-12-10 |
| Deployment on push to the old repo's `main` | Off: the Azure workflow is disabled | User, 2026-12-10 (not visible without login) |
| Old Cosmos DB | Not backed up, by decision; to be deleted in 4.8 | User decision, 2026-12-10 |
| Old Postgres | Not backed up, by decision; may be on the stopped Oracle instance | User decision, 2026-12-10 |
| New Auth0, Neon and Azure setup | Not created | Nothing built yet |

## Known problems

- `gh` (GitHub's command-line tool) wasn't installed when checked, so the user creates repos and changes GitHub settings on github.com.

## Recent sessions

Newest first, 5 at most.

- **2026-12-10 (4):** Installed `uv`, created the Django project with split settings, and ticked 1.1.
- **2026-12-10 (3):** Ticked 0.7 and moved tracking here. Ticked 0.4 (checked from outside, plus the user's dashboard checks). User dropped 0.3. Passed exit gate 0.
- **2026-12-10 (2):** Published the Flask snapshot and ticked 0.6. Created this repo, copied in the plan with details about the old repo removed, and pushed the first commit.
- **2026-12-10 (1):** Analyzed the old app, chose the Django rebuild, finalized the roadmap and set up tracking. Old repo made private, Flask work saved.
