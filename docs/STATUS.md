# Current status

Claude keeps this file up to date. It describes **now**; the plan is in [LAUNCH_ROADMAP.md](LAUNCH_ROADMAP.md).

**Last updated:** 2026-12-11

## Now

- **Phase:** 1, A secure skeleton, live on Azure. Exit gate 0 passed on 2026-12-10.
- **Phase 0 summary:** all tasks closed. 0.3 (database backups) was dropped by the user's decision; see the roadmap's change log. 0.4 was checked from outside (old site and API don't answer) plus the user's dashboard checks. Gate check: the new repo's history has only its own commits, and `legacy-flask` is on the old repo's GitHub.
- **Done in Phase 1:** 1.1. Checked 2026-12-10: `runserver` served Django's "install worked" page (HTTP 200); `manage.py check` passes for development, test and production (with fake values); production stops with a message naming every missing variable; `ruff check` passes.
- **Done:** 1.2. Checked 2026-12-11 by following the README in a fresh clone (with the uncommitted files copied in): Postgres started, `check --database default` passed, 11 tests passed, `runserver` served the welcome page and the admin sign-in page (HTTP 200). Development settings refused a remote database; production settings still load with fake values.
- **Done:** 1.3. Checked 2026-12-11: 29 tests pass, including two identities on one user and one identity refused for two users; `makemigrations --check` is clean; the development database was empty, then migrated, and `accounts_user` has no email or password column.
- **In progress:** 1.4. Sign-in with Google works on the user's PC (user reported, 2026-12-11). Checked from this side: one user with one Google identity, a signed-in session with Auth0's `sid` and no token stored, Auth0's page offers only Google and no password, 65 tests pass. Sign-out works with no extra page (user reported). The admin used Django's password form; it now uses our sign-in and sign-out (tests pass, and the redirects to Auth0 were checked on a running server; the user reported it works). **Left before ticking:** Microsoft, the production Auth0 application, and the user confirming the linked page. Committed, not pushed.
- **Branch:** `1.4-sign-in`, on top of `1.3-users` and `1.2-local-development` (each committed, none pushed).

## What exists

- `uv` manages Python 3.12 and dependencies (`pyproject.toml`, `uv.lock`). Run things with `uv run ...`; on this PC `uv` is installed as a Python module, so use `python -m uv run ...` if `uv` isn't on PATH.
- Packages: Django 6.1, `psycopg` 3 (added early so production settings load), `ruff` (with security checks on), `pytest`, `pytest-django` and `python-dotenv` (dev only).
- `config/settings/`: `base`, `development` (default for `manage.py`), `test` (used by `pytest`), `production` (default for `wsgi.py` and `asgi.py`).
- `docker-compose.yml`: Postgres 18 (Neon's default for new projects, checked in its docs 2026-12-11) on `127.0.0.1:5433`, because another program on this PC uses 5432.
- `config/database.py` reads `DATABASE_URL` and refuses non-local hosts in development and tests. `.env` is needed locally; copy `.env.example`.
- `README.md` has the setup steps, and `docs/SIGN_IN_SETUP.md` the Auth0 ones. `tests/` covers the database guard, accounts and sign-in.
- Sign-in: `accounts/oidc.py` (Authlib), `accounts/views.py`, `accounts/forms.py` (reserved usernames), plain unstyled pages in `templates/`. An account is created only once a username is chosen. No login token is stored, even on the server; sign-out uses Auth0's session ID (`sid`) instead.
- Admin: `accounts/admin_site.py` replaces Django's login, logout and password pages. Signed-in people who aren't admins get a 404. `config/apps.py` switches it on.
- `accounts` app: `User`, `Identity`, the `set_role` command, and `SessionBackend`, which loads signed-in users but can't check passwords. `is_staff` means admin, with full rights in the Django admin; there are no per-user permissions. Suspended admins lose their permissions, but blocking suspended users from every page is 1.5.
- The first migration has been run on the development database. Never edit `0001_initial.py` once it's committed; add new migrations.
- `check --deploy` still warns about HSTS, the HTTPS redirect and secure cookies. Those are task 1.6.

## Next step

**Task 1.5: deny by default**, while Microsoft (the rest of 1.4) waits for an Azure account. Read roadmap 1.5 and "Reference: access rules".

`LOGIN_URL` is already set. The home page and the four sign-in pages are the ones to mark public.

## Waiting on the user

- [ ] Reset their local accounts if they want to (`manage.py flush`), then sign in with the right Google account and run `set_role` again.
- [ ] Confirm that the `?from=invite` link landed on `/?from=invite`.
- [ ] `docs/SIGN_IN_SETUP.md` step 5 (Microsoft), which needs an Azure account with a subscription, and the production Auth0 application.
- [ ] Say when to push the branches.

## Watch for

- **Auth0 custom domain:** decide before real people sign up. It changes the issuer, which every `Identity` is stored against. It's free but needs a card for verification.
- **In 1.8:** behind Azure's proxy, Django must be told the request was HTTPS (`SECURE_PROXY_SSL_HEADER`), or the sign-in callback address will start with `http://` and Auth0 will refuse it.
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
| Auth0 (development) and Google sign-in | Working; passwords are off | Sign-in reported by user; login page checked 2026-12-11 |
| New Neon and Azure setup | Not created, as far as we know | Nothing reported yet, 2026-12-11 |

## Known problems

- Tools the user needs must be installed from their own terminal. Anything Claude installs into AppData from inside the desktop app is visible only to the app. This happened with `uv`; the user then installed it themselves and reported the tests pass in their terminal (2026-12-11).
- `gh` (GitHub's command-line tool) wasn't installed when checked, so the user creates repos and changes GitHub settings on github.com.

## Recent sessions

Newest first, 5 at most.

- **2026-12-11 (1):** Built the local environment and ticked 1.2. Built the user model, ran the first migration locally and ticked 1.3. Committed both, then wrote the sign-in code for 1.4.
- **2026-12-10 (4):** Installed `uv`, created the Django project with split settings, and ticked 1.1.
- **2026-12-10 (3):** Ticked 0.7 and moved tracking here. Ticked 0.4 (checked from outside, plus the user's dashboard checks). User dropped 0.3. Passed exit gate 0.
- **2026-12-10 (2):** Published the Flask snapshot and ticked 0.6. Created this repo, copied in the plan with details about the old repo removed, and pushed the first commit.
- **2026-12-10 (1):** Analyzed the old app, chose the Django rebuild, finalized the roadmap and set up tracking. Old repo made private, Flask work saved.
