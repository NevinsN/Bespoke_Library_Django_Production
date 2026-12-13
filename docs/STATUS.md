# Current status

Claude keeps this file up to date. It describes **now**; the plan is in [LAUNCH_ROADMAP.md](LAUNCH_ROADMAP.md).

**Last updated:** 2026-12-13

## Now

- **Phase:** 1, A secure skeleton, live on Azure. Phase 0 closed on 2026-12-10 (0.3, backups, dropped by the user).
- **Done in Phase 1:** 1.1, 1.2, 1.3, 1.5, 1.6, 1.7, 1.8a, 1.8b and 1.8c, each checked against its "Done when" (how is in this file's Git history).
- **In progress:** 1.4. Google sign-in, sign-out, the admin and returning to the requested page all work with real Auth0 on the user's PC (user reported, 2026-12-11). No token is stored, and Auth0 offers no password option (checked). **Left before ticking:** Microsoft and the production Auth0 application, both planned for 1.8e.
- **1.8c ticked 2026-12-13.** Checked from here: the home page loads at Azure's address, HTTP redirects to HTTPS, `/admin/` redirects to the admin login, the admin's CSS loads with an immutable cache header, and after 11 idle minutes the first request took 23.5 s and the next 0.4 s (it slept and woke). The idle timer moved to 1.8d (user's decision). **Not yet checked:** whether the live app can reach Neon; nothing checked so far touches the database.
- **Azure billing:** the subscription is a "Microsoft Azure Plan" (pay-as-you-go), with no spending limit, so charges would be real.
- **Branch:** `1.8c-container-app`, from `main`. It holds only STATUS and roadmap updates. Not committed since 2026-12-11.

## What exists

- `uv` manages Python 3.12 and dependencies (`pyproject.toml`, `uv.lock`). Run things with `uv run ...`; on this PC `uv` is installed as a Python module, so use `python -m uv run ...` if `uv` isn't on PATH.
- Packages: Django 6.1, `psycopg` 3, Authlib with `requests`, Gunicorn, WhiteNoise and `certifi`. Dev only: `ruff` (with security checks on), `pytest`, `pytest-django` and `python-dotenv`.
- `config/settings/`: `base`, `development` (default for `manage.py`), `test` (used by `pytest`), `production` (default for `wsgi.py` and `asgi.py`).
- `docker-compose.yml`: Postgres 18 on `127.0.0.1:5433` (5432 is taken on this PC). `config/database.py` refuses non-local databases in development and tests. Copy `.env.example` to `.env`.
- `README.md` has the setup steps, and `docs/SIGN_IN_SETUP.md` the Auth0 ones. `tests/` has 90 tests. `.github/workflows/checks.yml` runs them on pull requests.
- Sign-in: `accounts/oidc.py` (Authlib), `accounts/views.py`, `accounts/forms.py` (reserved usernames), plain unstyled pages in `templates/`. An account is created only once a username is chosen. No login token is stored, even on the server; sign-out uses Auth0's session ID (`sid`) instead.
- Admin: `accounts/admin_site.py` replaces Django's login, logout and password pages. Signed-in people who aren't admins get a 404. `config/apps.py` switches it on.
- `accounts` app: `User`, `Identity`, the `set_role` command, and `SessionBackend`, which loads signed-in users but can't check passwords. `is_staff` means admin, with full rights in the Django admin; there are no per-user permissions.
- Private by default: `LoginRequiredMiddleware`, with `@login_not_required` on public views and the approved list in `tests/test_private_by_default.py`. `SuspendedUserMiddleware` shows suspended people one page. `REST_FRAMEWORK` in `base.py` already requires sign-in, but **REST Framework isn't installed yet**, so test that setting when it is.
- Never edit a committed migration such as `0001_initial.py`; add new ones.
- Container: `Dockerfile` (Gunicorn, 1 process with 8 threads, no access log because addresses can include invite links), WhiteNoise for static files, and `.dockerignore`, which lists what to include, so **new apps must be added there**. Production logs only warnings and errors.
- Neon: `scripts/neon-app-role.sql` made the limited `bespoke_app` role. `check_database_role` proves a database user can read tables but can't create, change, empty or drop them.
- `.github/workflows/publish-image.yml`: after each merge to `main`, builds the image, runs `scripts/check-container.sh`, and pushes `ghcr.io/nevinsn/bespoke-library` tagged with the commit and `main`, signing in with the run's GITHUB_TOKEN. The package is public. Azure doesn't pick up new images by itself yet (1.8d).
- Browser protections: `config/csp.py` builds the Content Security Policy for every environment (no inline or outside scripts or styles, so use files in `static/`). HTTPS, HSTS and `__Host-` cookies are in `production.py` only.

## Next step

**Merge the 1.8c branch, then start 1.8d, deploy on merge** (roadmap 1.8d). First, with the user's go-ahead, commit the STATUS and roadmap changes on `1.8c-container-app`, push, and open a pull request into `main`. After it's merged, branch `1.8d-deploy` from `main`.

The app is `bespoke-library` in resource group `bespoke-library`, environment `bespoke-library-env`, all West US 2, at `https://bespoke-library.salmondune-67f9961e.westus2.azurecontainerapps.io`. It runs `ghcr.io/nevinsn/bespoke-library:main` with ¼ CPU, 0.5 Gi, "Don't save logs", ingress on port 8000 (HTTPS only), scale 0 to 1. Secrets: `secret-key`, `database-url` (`bespoke_app`, direct address) and `oidc-client-secret` (placeholder), referenced as `SECRET_KEY`, `DATABASE_URL` and `OIDC_CLIENT_SECRET`. `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS` are set to that address. `OIDC_ISSUER` and `OIDC_CLIENT_ID` are placeholders.

1.8d needs:
1. GitHub signs in to Azure through Entra workload identity (a federated credential, so there's no password). The user creates it in the portal; plan the exact steps first, and limit it to this resource group.
2. A migration step that runs before the new version starts. A failed migration must leave the old version running.
3. The idle timer: `template.scale.cooldownPeriod` (seconds, default 300; Microsoft's ARM/Bicep reference for `Microsoft.App/containerApps`). The portal doesn't offer it. Check the cost against the free grant before setting 1800.
4. Prove the live app can reach Neon. Migrations running from the deploy would do it.

OIDC values stay placeholders until 1.8e, so sign-in won't work on Azure yet. The app uses Neon's direct address. If it ever uses the pooled one, set `DISABLE_SERVER_SIDE_CURSORS = True`.

For one-off commands against Neon, use the git-ignored `.env.neon-owner` (owner, direct) and `.env.neon-app` (`bespoke_app`, direct) with the image, for example `docker run --rm --env-file .env.neon-app bespoke-library python manage.py check_database_role`. Never read or print those files. Set real Neon passwords with Neon's Reset password (Branches > Primary > Roles & Databases), never with SQL: Neon keeps SQL text, passwords included.

## Waiting on the user

- [ ] Optional: delete the merged branches on GitHub (1.1 to 1.8b, and `1.8c-azure`). `throwaway-failing-test` is gone (`git ls-remote`, 2026-12-13).
- [ ] Optional: `manage.py flush` clears the two local test accounts.
- [ ] Go-ahead to commit, push and open the 1.8c pull request.
- [ ] For 1.8e: the site's address, whether to use an Auth0 custom domain, Microsoft sign-in (`docs/SIGN_IN_SETUP.md` step 5) and the production Auth0 application.

## Watch for

- **Auth0 custom domain:** decide before real people sign up. It changes the issuer, which every `Identity` is stored against. It's free but needs a card for verification.
- **In 1.8:** `SECURE_PROXY_SSL_HEADER` is set. Microsoft's docs say Container Apps overwrites `X-Forwarded-Proto`, which makes that safe (read 2026-12-11); check again before using any other host. Default health probes are TCP, so they aren't affected by the HTTPS redirect. An HTTP probe would be.
- **Oracle:** if the stopped instance is restarted, the old API may start with it and be reachable by IP; disable its services first. Why it stopped is unknown, and the user has no dashboard access for now; find out before choosing it as the fallback host.

## Outside the repo

| Thing | State | How we know |
|---|---|---|
| Old repo | Private, no forks | Checked with no login; forks reported by user, 2026-12-10 |
| Flask snapshot repo | Public, one commit | Checked with no login, 2026-12-10 |
| This repo on GitHub | Public; secret scanning and push protection on | Settings reported by user, 2026-12-10 |
| Rules for `main` | Pull request required; `Lint and tests`, `Dependency vulnerabilities` and `Container image` required; no force pushes or deletion | Checked through GitHub's API, 2026-12-11 |
| Old API | Doesn't answer; its custom domain has no DNS record. The Oracle instance exists but is stopped; it also ran other projects | DNS checked 2026-12-10; Oracle reported by user |
| Render, Railway | Render apps suspended; Railway empty, trial expired | User, 2026-12-10 |
| Old frontend (Azure Static Web Apps) | Not loading: custom domain has no DNS record, default address returns 404 | Checked 2026-12-10 |
| Deployment on push to the old repo's `main` | Off: the Azure workflow is disabled | User, 2026-12-10 (not visible without login) |
| Old Cosmos DB | Not backed up, by decision; to be deleted in 4.8 | User decision, 2026-12-10 |
| Old Postgres | Not backed up, by decision; may be on the stopped Oracle instance | User decision, 2026-12-10 |
| Auth0 (development) and Google sign-in | Working; passwords are off | Sign-in reported by user; login page checked 2026-12-11 |
| New Neon and Azure setup | Neon project in AWS Oregon, Postgres 18, with the limited `bespoke_app` role; migrations applied. Azure: Microsoft Azure Plan, active, Container App `bespoke-library` in West US 2, running with secrets, scale 0 to 1 (home page checked 2026-12-13), monthly budget with alerts (amount as suggested, $1, assumed); existing items are the old Static Web App (Global) and a shared dashboard (West US 2) | User, 2026-12-11 |

## Known problems

- Tools the user needs must be installed from their own terminal: anything Claude installs into AppData from the desktop app is visible only to the app.
- `manage.py check --database default` **doesn't connect to Postgres**, so it proved nothing when 1.2 was checked with it. The tests and migrations did connect. Use `migrate --check` instead.
- `gh` (GitHub's command-line tool) wasn't installed when checked, so the user creates repos and changes GitHub settings on github.com.

## Recent sessions

Newest first, 5 at most.

- **2026-12-13:** Confirmed `throwaway-failing-test` is gone. User finished the Container App (secrets, environment variables, scale). Checked the live home page, admin styles and sleep from here, and ticked 1.8c. Found the idle-timer setting (`cooldownPeriod`); the user moved it to 1.8d.
- **2026-12-11 (3):** User merged 1.8b (pull request 5). Set the Azure budget. User approved a public ghcr.io image; added `publish-image.yml`, merged as pull request 6, and checked its first run and an anonymous pull. User created the Container App (part 1). Stopped partway through part 2.
- **2026-12-11 (2):** Ticked 1.8a and 1.8b: required `Container image` for `main`, moved the region west, created Neon with the limited `bespoke_app` role and ran migrations there.
- **2026-12-11 (1):** Ticked 1.2, 1.3, 1.5, 1.6 and 1.7; built sign-in for 1.4 (Google works); protected `main`; split 1.8 and built the container.
- **2026-12-10 (4):** Installed `uv`, created the Django project with split settings, and ticked 1.1.
