# Current status

Claude keeps this file up to date. It describes **now**; the plan is in [LAUNCH_ROADMAP.md](LAUNCH_ROADMAP.md).

**Last updated:** 2026-12-11

## Now

- **Phase:** 1, A secure skeleton, live on Azure. Exit gate 0 passed on 2026-12-10.
- **Phase 0:** closed. 0.3 (database backups) was dropped by the user's decision; see the roadmap's change log.
- **Done in Phase 1:** 1.1, 1.2, 1.3, 1.5, 1.6 and 1.7, each checked against its "Done when" (details are in this file's Git history). 1.7 was proved by pull request 3, a deliberately failing test: GitHub's API shows the check failed and it was closed unmerged, and the user reported that GitHub refused the merge.
- **In progress:** 1.4. Google sign-in, sign-out, the admin and returning to the requested page all work with real Auth0 on the user's PC (user reported, 2026-12-11). No token is stored, and Auth0 offers no password option (checked). **Left before ticking:** Microsoft and the production Auth0 application, both planned for 1.8e.
- **In progress:** 1.8a. Checked on this PC, 2026-12-11: the image builds and `scripts/check-container.sh` passes with Azure's limits (¼ CPU, 0.5 GB); the first page came about 8 seconds after starting, using 75 MB. With `verify-full`, the app refused a database with an unknown certificate, the wrong name or no encryption, and accepted a correct one; Neon's real certificate passes. The site recovered from a database restart. **Left before ticking:** the new "Container image" check passing on GitHub and being required for `main`.
- **Branch:** `1.8a-container`, from `main` (which has 1.2 to 1.7). It holds 1.8a and the notes that finish 1.7. Committed and pushed, 2026-12-11; check GitHub for whether it's merged.

## What exists

- `uv` manages Python 3.12 and dependencies (`pyproject.toml`, `uv.lock`). Run things with `uv run ...`; on this PC `uv` is installed as a Python module, so use `python -m uv run ...` if `uv` isn't on PATH.
- Packages: Django 6.1, `psycopg` 3, Authlib with `requests`, Gunicorn, WhiteNoise and `certifi`. Dev only: `ruff` (with security checks on), `pytest`, `pytest-django` and `python-dotenv`.
- `config/settings/`: `base`, `development` (default for `manage.py`), `test` (used by `pytest`), `production` (default for `wsgi.py` and `asgi.py`).
- `docker-compose.yml`: Postgres 18 (Neon's default for new projects, checked in its docs 2026-12-11) on `127.0.0.1:5433`, because another program on this PC uses 5432.
- `config/database.py` reads `DATABASE_URL` and refuses non-local hosts in development and tests. `.env` is needed locally; copy `.env.example`.
- `README.md` has the setup steps, and `docs/SIGN_IN_SETUP.md` the Auth0 ones. `tests/` has 84 tests. `.github/workflows/checks.yml` runs them on pull requests.
- Sign-in: `accounts/oidc.py` (Authlib), `accounts/views.py`, `accounts/forms.py` (reserved usernames), plain unstyled pages in `templates/`. An account is created only once a username is chosen. No login token is stored, even on the server; sign-out uses Auth0's session ID (`sid`) instead.
- Admin: `accounts/admin_site.py` replaces Django's login, logout and password pages. Signed-in people who aren't admins get a 404. `config/apps.py` switches it on.
- `accounts` app: `User`, `Identity`, the `set_role` command, and `SessionBackend`, which loads signed-in users but can't check passwords. `is_staff` means admin, with full rights in the Django admin; there are no per-user permissions.
- Private by default: `LoginRequiredMiddleware`, with `@login_not_required` on public views and the approved list in `tests/test_private_by_default.py`. `SuspendedUserMiddleware` shows suspended people one page. `REST_FRAMEWORK` in `base.py` already requires sign-in, but **REST Framework isn't installed yet**, so test that setting when it is.
- The first migration has been run on the development database. Never edit `0001_initial.py` once it's committed; add new migrations.
- Container: `Dockerfile` (Gunicorn, 1 process with 8 threads, no access log because addresses can include invite links), WhiteNoise for static files, and `.dockerignore`, which lists what to include, so **new apps must be added there**. Production logs only warnings and errors.
- Browser protections: `config/csp.py` builds the Content Security Policy for every environment (no inline or outside scripts or styles, so use files in `static/`). HTTPS, HSTS and `__Host-` cookies are in `production.py` only.

## Next step

**Finish 1.8a.**
1. The user opens a pull request from `1.8a-container`, merge it when all three checks pass, and add `Container image` to the `Protect main` ruleset.
2. Confirm both through GitHub's API (no login needed), then tick 1.8a.

**Then 1.8b, the database.** Read roadmap 1.8b, which has the region. Give the user steps to create the Neon project; they enter all passwords themselves. If the app uses Neon's pooled address, set `DISABLE_SERVER_SIDE_CURSORS = True`, because its pooler doesn't keep sessions.

## Waiting on the user

- [ ] Open and merge the pull request from `1.8a-container`, then require `Container image` for `main`.
- [ ] Delete the `throwaway-failing-test` branch on GitHub. It must never be merged. The merged 1.1 to 1.7 branches can go too.
- [ ] For 1.8b: a Neon account. Agree to the proposed regions (Neon in Ohio, Azure in Illinois).
- [ ] For 1.8c: an Azure account with an active subscription. They may have one already, because the old frontend was on Azure.
- [ ] For 1.8e: the site's address, whether to use an Auth0 custom domain, Microsoft sign-in (`docs/SIGN_IN_SETUP.md` step 5) and the production Auth0 application.
- [ ] Optional: the local database has two test accounts. `manage.py flush` clears them.

## Watch for

- **Auth0 custom domain:** decide before real people sign up. It changes the issuer, which every `Identity` is stored against. It's free but needs a card for verification.
- **In 1.8:** `SECURE_PROXY_SSL_HEADER` is set. Microsoft's docs say Container Apps overwrites `X-Forwarded-Proto`, which makes that safe (read 2026-12-11); check again before using any other host. Default health probes are TCP, so they aren't affected by the HTTPS redirect. An HTTP probe would be.
- **When the Oracle instance is restarted** for the user's other projects, the old API may start with it. Before or right after restarting, disable the old API's services so they can't start on boot. The old custom domains are gone, but the server's IP would still expose the old app.
- Why Oracle stopped is still unknown, and the user has lost dashboard access for now. Find out before choosing Oracle as the fallback host.

## Outside the repo

| Thing | State | How we know |
|---|---|---|
| Old repo | Private, no forks | Checked with no login; forks reported by user, 2026-12-10 |
| Flask snapshot repo | Public, one commit | Checked with no login, 2026-12-10 |
| This repo on GitHub | Public; secret scanning and push protection on | Settings reported by user, 2026-12-10 |
| Rules for `main` | Pull request required, both checks required, no force pushes or deletion | Checked 2026-12-11 |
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
- `manage.py check --database default` **doesn't connect to Postgres**, so it proved nothing when 1.2 was checked with it. The tests and migrations did connect. Use `migrate --check` instead.
- `gh` (GitHub's command-line tool) wasn't installed when checked, so the user creates repos and changes GitHub settings on github.com.

## Recent sessions

Newest first, 5 at most.

- **2026-12-11 (1):** Built the local environment and ticked 1.2. Built the user model, ran the first migration locally and ticked 1.3. Committed both. Built sign-in for 1.4 (Google works), connected the admin to it, and ticked 1.5, 1.6 and 1.7. Merged 1.2 to 1.7 into `main` and protected it. Split 1.8, built the container, and chose central US.
- **2026-12-10 (4):** Installed `uv`, created the Django project with split settings, and ticked 1.1.
- **2026-12-10 (3):** Ticked 0.7 and moved tracking here. Ticked 0.4 (checked from outside, plus the user's dashboard checks). User dropped 0.3. Passed exit gate 0.
- **2026-12-10 (2):** Published the Flask snapshot and ticked 0.6. Created this repo, copied in the plan with details about the old repo removed, and pushed the first commit.
- **2026-12-10 (1):** Analyzed the old app, chose the Django rebuild, finalized the roadmap and set up tracking. Old repo made private, Flask work saved.
