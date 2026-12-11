# Current status

Claude keeps this file up to date. It describes **now**; the plan is in [LAUNCH_ROADMAP.md](LAUNCH_ROADMAP.md).

**Last updated:** 2026-12-11

## Now

- **Phase:** 1, A secure skeleton, live on Azure. Phase 0 closed on 2026-12-10 (0.3, backups, dropped by the user).
- **Done in Phase 1:** 1.1, 1.2, 1.3, 1.5, 1.6, 1.7, 1.8a and 1.8b, each checked against its "Done when" (how is in this file's Git history).
- **In progress:** 1.4. Google sign-in, sign-out, the admin and returning to the requested page all work with real Auth0 on the user's PC (user reported, 2026-12-11). No token is stored, and Auth0 offers no password option (checked). **Left before ticking:** Microsoft and the production Auth0 application, both planned for 1.8e.
- **In progress:** 1.8c, Azure by hand. Done so far: a monthly budget with email alerts; the image published publicly on ghcr.io by `publish-image.yml`; the Container App `bespoke-library` created in West US 2 without its secrets (part 1). Part 2 was stopped at its step 2, adding secrets. The user said only that they "got to step 2", so it's **unknown whether any secrets were added**. The subscription is a "Microsoft Azure Plan" (pay-as-you-go), which has no spending limit, so charges would be real.
- **Branch:** `1.8c-container-app`, from `main` (which has 1.2 to 1.8b and `publish-image.yml`, merged as pull request 6). It holds only STATUS updates, committed and pushed 2026-12-11.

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

**Finish 1.8c, part 2** (roadmap 1.8c). The app is `bespoke-library` in resource group `bespoke-library`, environment `bespoke-library-env`, all West US 2. Address: `https://bespoke-library.salmondune-67f9961e.westus2.azurecontainerapps.io`. Last checked 2026-12-11: HTTP redirects to HTTPS, and HTTPS timed out because the app can't start without secrets. Part 1 set image `ghcr.io/nevinsn/bespoke-library:main` (public, no sign-in), ¼ CPU, 0.5 Gi, "Don't save logs", ingress on port 8000 with insecure connections refused, and `ALLOWED_HOSTS=localhost`, `CSRF_TRUSTED_ORIGINS=https://localhost`, `OIDC_ISSUER=https://login.example.com/`, `OIDC_CLIENT_ID=set-in-1.8e`.

First ask the user to look at **Settings > Secrets** and say which of these exist. Then continue with the rest:
1. The user makes a `SECRET_KEY` in their own terminal: `python -c "import secrets; print(secrets.token_urlsafe(50))"`. Claude must never see it.
2. Container Apps secrets: `secret-key` (that value), `database-url` (the whole `DATABASE_URL` value from `.env.neon-app`, which is `bespoke_app` on the direct address) and `oidc-client-secret` (`set-in-1.8e`).
3. **Application > Containers > Edit and deploy**, container `bespoke-library`, environment variables: set `ALLOWED_HOSTS` to the address's host, and `CSRF_TRUSTED_ORIGINS` to `https://` plus the host. Add `SECRET_KEY`, `DATABASE_URL` and `OIDC_CLIENT_SECRET`, each set to "Reference a secret".
4. **Scale** tab: minimum 0, maximum 1 replicas. Then **Create**.
5. Check from here: the home page loads and the admin's styles load (as in `scripts/check-container.sh`), then that the app goes to sleep when idle (1.8c's "Done when").
6. Idle timer: Microsoft's scaling page (read 2026-12-11) gives a 300-second cool-down but no way to change it. Find out how, or record that it can't be changed, before promising 30 minutes.

OIDC values stay placeholders until 1.8e, so sign-in won't work on Azure yet. The app uses Neon's direct address. If it ever uses the pooled one, set `DISABLE_SERVER_SIDE_CURSORS = True`.

For one-off commands against Neon, use the git-ignored `.env.neon-owner` (owner, direct) and `.env.neon-app` (`bespoke_app`, direct) with the image, for example `docker run --rm --env-file .env.neon-app bespoke-library python manage.py check_database_role`. Never read or print those files. Set real Neon passwords with Neon's Reset password (Branches > Primary > Roles & Databases), never with SQL: Neon keeps SQL text, passwords included.

## Waiting on the user

- [ ] Delete the `throwaway-failing-test` branch on GitHub. It must never be merged. The user reported deleting it on 2026-12-11, but `git ls-remote` still listed it afterwards, and `1.7-tests-on-pull-requests` (merged) was gone instead. The merged 1.1 to 1.8b branches can go too.
- [ ] Optional: `manage.py flush` clears the two local test accounts.
- [ ] For 1.8c: finish part 2 of the Container App (see Next step), starting by saying which secrets already exist.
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
| New Neon and Azure setup | Neon project in AWS Oregon, Postgres 18, with the limited `bespoke_app` role; migrations applied. Azure: Microsoft Azure Plan, active, Container App `bespoke-library` in West US 2 (part 2, secrets, unfinished), monthly budget with alerts (amount as suggested, $1, assumed); existing items are the old Static Web App (Global) and a shared dashboard (West US 2) | User, 2026-12-11 |

## Known problems

- Tools the user needs must be installed from their own terminal: anything Claude installs into AppData from the desktop app is visible only to the app.
- `manage.py check --database default` **doesn't connect to Postgres**, so it proved nothing when 1.2 was checked with it. The tests and migrations did connect. Use `migrate --check` instead.
- `gh` (GitHub's command-line tool) wasn't installed when checked, so the user creates repos and changes GitHub settings on github.com.

## Recent sessions

Newest first, 5 at most.

- **2026-12-11 (3):** User merged 1.8b (pull request 5). Set the Azure budget. User approved a public ghcr.io image; added `publish-image.yml`, merged as pull request 6, and checked its first run and an anonymous pull. User created the Container App (part 1). Stopped partway through part 2.
- **2026-12-11 (2):** User merged pull request 4 and required `Container image` for `main`; both confirmed through GitHub's API. Ticked 1.8a. Started branch `1.8b-database`. User confirmed Azure is active and chose to move the region west (Neon Oregon, Azure West US 2); recorded in the roadmap. User created the Neon project; wrote and tested the app role script, which the user ran on Neon. Added `check_database_role`, ran migrations on Neon, proved `bespoke_app` is limited and ticked 1.8b.
- **2026-12-11 (1):** Built the local environment and ticked 1.2. Built the user model, ran the first migration locally and ticked 1.3. Committed both. Built sign-in for 1.4 (Google works), connected the admin to it, and ticked 1.5, 1.6 and 1.7. Merged 1.2 to 1.7 into `main` and protected it. Split 1.8, built the container, and chose central US.
- **2026-12-10 (4):** Installed `uv`, created the Django project with split settings, and ticked 1.1.
- **2026-12-10 (3):** Ticked 0.7 and moved tracking here. Ticked 0.4 (checked from outside, plus the user's dashboard checks). User dropped 0.3. Passed exit gate 0.
