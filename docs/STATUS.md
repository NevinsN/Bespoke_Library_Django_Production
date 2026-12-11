# Current status

Claude keeps this file up to date. It describes **now**; the plan is in [LAUNCH_ROADMAP.md](LAUNCH_ROADMAP.md).

**Last updated:** 2026-12-11

## Now

- **Phase:** 1, A secure skeleton, live on Azure. Exit gate 0 passed on 2026-12-10.
- **Phase 0 summary:** all tasks closed. 0.3 (database backups) was dropped by the user's decision; see the roadmap's change log. 0.4 was checked from outside (old site and API don't answer) plus the user's dashboard checks. Gate check: the new repo's history has only its own commits, and `legacy-flask` is on the old repo's GitHub.
- **Done in Phase 1:** 1.1, 1.2, 1.3 and 1.5, each checked against its "Done when" (details are in this file's Git history).
- **Done:** 1.6. Checked 2026-12-11: `check --deploy` is clean with production settings and invented values, with three warnings silenced on purpose (reasons are in `production.py`); 84 tests pass; in a real browser, injected inline and outside scripts were blocked, the admin worked with no violations, and Sign out reached Auth0. HTTPS itself can't be checked until 1.8.
- **In progress:** 1.4. Sign-in with Google works on the user's PC (user reported, 2026-12-11). Checked from this side: one user with one Google identity, a signed-in session with Auth0's `sid` and no token stored, Auth0's page offers only Google and no password, 65 tests pass. Sign-out works with no extra page (user reported). The admin used Django's password form; it now uses our sign-in and sign-out (tests pass, and the redirects to Auth0 were checked on a running server; the user reported it works). Returning to the requested page works with real Auth0 (user reported). **Left before ticking:** Microsoft and the production Auth0 application.
- **In progress:** 1.7. `.github/workflows/checks.yml` is written and valid. Its steps pass in a clean Linux container, and each one failed when given a deliberate mistake (2026-12-11). **Not run on GitHub yet**, and `main` isn't protected.
- **Branch:** `1.7-tests-on-pull-requests`, on top of `1.6-browser-protections`. 1.2 to 1.6 are pushed but weren't merged into `main` when checked on 2026-12-11. One pull request from the 1.7 branch covers them all.

## What exists

- `uv` manages Python 3.12 and dependencies (`pyproject.toml`, `uv.lock`). Run things with `uv run ...`; on this PC `uv` is installed as a Python module, so use `python -m uv run ...` if `uv` isn't on PATH.
- Packages: Django 6.1, `psycopg` 3 (added early so production settings load), `ruff` (with security checks on), `pytest`, `pytest-django` and `python-dotenv` (dev only).
- `config/settings/`: `base`, `development` (default for `manage.py`), `test` (used by `pytest`), `production` (default for `wsgi.py` and `asgi.py`).
- `docker-compose.yml`: Postgres 18 (Neon's default for new projects, checked in its docs 2026-12-11) on `127.0.0.1:5433`, because another program on this PC uses 5432.
- `config/database.py` reads `DATABASE_URL` and refuses non-local hosts in development and tests. `.env` is needed locally; copy `.env.example`.
- `README.md` has the setup steps, and `docs/SIGN_IN_SETUP.md` the Auth0 ones. `tests/` covers the database guard, accounts and sign-in.
- Sign-in: `accounts/oidc.py` (Authlib), `accounts/views.py`, `accounts/forms.py` (reserved usernames), plain unstyled pages in `templates/`. An account is created only once a username is chosen. No login token is stored, even on the server; sign-out uses Auth0's session ID (`sid`) instead.
- Admin: `accounts/admin_site.py` replaces Django's login, logout and password pages. Signed-in people who aren't admins get a 404. `config/apps.py` switches it on.
- `accounts` app: `User`, `Identity`, the `set_role` command, and `SessionBackend`, which loads signed-in users but can't check passwords. `is_staff` means admin, with full rights in the Django admin; there are no per-user permissions.
- Private by default: `LoginRequiredMiddleware`, with `@login_not_required` on public views and the approved list in `tests/test_private_by_default.py`. `SuspendedUserMiddleware` shows suspended people one page. `REST_FRAMEWORK` in `base.py` already requires sign-in, but **REST Framework isn't installed yet**, so test that setting when it is.
- The first migration has been run on the development database. Never edit `0001_initial.py` once it's committed; add new migrations.
- Browser protections: `config/csp.py` builds the Content Security Policy for every environment (no inline or outside scripts or styles, so use files in `static/`). HTTPS, HSTS and `__Host-` cookies are in `production.py` only.

## Next step

**Finish task 1.7.** The branch `1.7-tests-on-pull-requests` is pushed.
1. The user opens a pull request from it into `main`. Both checks should pass: "Lint and tests" and "Dependency vulnerabilities".
2. They merge it, then protect `main` (Settings > Rules > Rulesets): require a pull request with 0 approvals, require both checks, block force pushes.
3. Prove it with a throwaway pull request that has a failing test: GitHub must refuse the merge. Close it, then tick 1.7.

Then 1.8, deploy. It's size L, so split it up first, and it needs the user's Azure and Neon accounts.

## Waiting on the user

- [ ] Reset their local accounts if they want to (`manage.py flush`), then sign in with the right Google account and run `set_role` again.
- [ ] `docs/SIGN_IN_SETUP.md` step 5 (Microsoft), which needs an Azure account with a subscription, and the production Auth0 application.
- [ ] Open the pull request from `1.7-tests-on-pull-requests`, merge it once both checks pass, and protect `main` (see Next step).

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

- **2026-12-11 (1):** Built the local environment and ticked 1.2. Built the user model, ran the first migration locally and ticked 1.3. Committed both. Built sign-in for 1.4 (Google works), connected the admin to it, and ticked 1.5 and 1.6.
- **2026-12-10 (4):** Installed `uv`, created the Django project with split settings, and ticked 1.1.
- **2026-12-10 (3):** Ticked 0.7 and moved tracking here. Ticked 0.4 (checked from outside, plus the user's dashboard checks). User dropped 0.3. Passed exit gate 0.
- **2026-12-10 (2):** Published the Flask snapshot and ticked 0.6. Created this repo, copied in the plan with details about the old repo removed, and pushed the first commit.
- **2026-12-10 (1):** Analyzed the old app, chose the Django rebuild, finalized the roadmap and set up tracking. Old repo made private, Flask work saved.
