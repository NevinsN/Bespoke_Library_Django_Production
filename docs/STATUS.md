# Current status

Claude keeps this file up to date. It describes **now**; the plan is in [LAUNCH_ROADMAP.md](LAUNCH_ROADMAP.md).

**Last updated:** 2026-12-13

## Now

- **Phase:** 1, A secure skeleton, live on Azure. Phase 0 closed on 2026-12-10 (0.3, backups, dropped by the user).
- **Done in Phase 1:** 1.1, 1.2, 1.3, 1.5, 1.6, 1.7, 1.8a, 1.8b and 1.8c, each checked against its "Done when" (how is in this file's Git history).
- **In progress:** 1.4. Google sign-in, sign-out, the admin and returning to the requested page all work with real Auth0 on the user's PC (user reported, 2026-12-11). No token is stored, and Auth0 offers no password option (checked). **Left before ticking:** Microsoft and the production Auth0 application, both planned for 1.8e.
- **In progress:** 1.8d, deploy on merge. Started 2026-12-13. The user chose: migrations in a Container Apps job in Azure, and a custom role for GitHub's Azure identity that can't read secrets (both in the roadmap). Step 1 done: job `bespoke-library-migrate` (command `python`, arguments `manage.py, migrate, --noinput`, secret `migration-database-url` as `DATABASE_URL`, invented values for the other required settings) ran successfully by hand on 2026-12-13 (user reported). The first run failed because the `DATABASE_URL` edit wasn't stored: on a job's Containers page, the side panel's Save only makes a draft, and the toolbar's **Apply** stores it. The same image and settings also ran `migrate --plan` from this PC (checked).
- **Azure reaches Neon:** the migration job succeeded with the owner role (user reported), and the live app answered `/admin/` with a 302, not a 500, when sent an invented session cookie, which forces a lookup as `bespoke_app` (checked 2026-12-13).
- **Azure billing:** the subscription is a "Microsoft Azure Plan" (pay-as-you-go), with no spending limit, so charges would be real.
- **Branch:** `1.8d-first-deploy`, from `main` after pull request 8 (the deploy job) was merged. Holds `migrate_for_deploy`, its tests, the `deploy.sh` fix and STATUS updates, not committed.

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
- `.github/workflows/publish-image.yml` ("Publish and deploy"): after each merge to `main`, the `publish` job builds the image, runs `scripts/check-container.sh` and pushes `ghcr.io/nevinsn/bespoke-library` tagged with the commit and `main`. The `deploy` job (environment `production`, `azure/login` v3.1.0 pinned by commit, no stored password) runs `scripts/deploy.sh`: starts the migration job with the commit's image for that run only, waits for `Succeeded`, then `az containerapp update --image`, waits until the latest revision is the latest ready one, and checks the home page. First runs failed; see Next step.
- Browser protections: `config/csp.py` builds the Content Security Policy for every environment (no inline or outside scripts or styles, so use files in `static/`). HTTPS, HSTS and `__Host-` cookies are in `production.py` only.

## Next step

**Commit the migration-job fix on `1.8d-first-deploy`, open a pull request, and watch the deploy after merge** (roadmap 1.8d, step 5 below). Steps 1 to 4, the Azure and GitHub setup, are done.

The app is `bespoke-library` in resource group `bespoke-library`, environment `bespoke-library-env`, all West US 2, at `https://bespoke-library.salmondune-67f9961e.westus2.azurecontainerapps.io`. It runs `ghcr.io/nevinsn/bespoke-library:main` with ¼ CPU, 0.5 Gi, ingress on port 8000 (HTTPS only), scale 0 to 1. Secrets: `secret-key`, `database-url` (`bespoke_app`, direct) and `oidc-client-secret` (placeholder).

1. **(Done 2026-12-13) Migration job (user, portal).** A Container Apps job `bespoke-library-migrate` in `bespoke-library-env`: manual trigger, image `ghcr.io/nevinsn/bespoke-library:main`, ¼ CPU, 0.5 Gi, no retries, command `python manage.py migrate --noinput`. Secret `migration-database-url` set by the user from `.env.neon-owner` (owner, direct); Claude never sees it. Environment: `DATABASE_URL` referencing that secret; the other required settings (`SECRET_KEY`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, `OIDC_*`) get invented values, since `migrate` doesn't use them. Run it once by hand; success proves Azure reaches Neon.
2. **(Done 2026-12-13) Identity (user, portal).** User-assigned managed identity `bespoke-library-deploy` in `bespoke-library`, West US 2, with federated credential `github-production`. This repo was created after GitHub's July 2026 change, so tokens use immutable subjects: `repo:NevinsN@47232970/Bespoke_Library_Django_Production@1491918222:environment:production` (owner and repo IDs from GitHub's public API; the portal's subject matched, user reported). Only the first deploy proves GitHub sends that subject; if `azure/login` fails, its error shows the real one.
3. **(Done 2026-12-13) Custom role (user, portal).** `Bespoke Library deployer`, assignable only on `bespoke-library`, assigned to `bespoke-library-deploy` there (user reported). 17 actions, checked from the JSON tab: `containerApps` read and write, `containerApps/revisions/read`, `jobs` read, `jobs/start/action`, `jobs/executions/read`, `managedEnvironments` read and `join/action`, `operations/read`, and the eight `locations/*operation{statuses,results}/read` for container apps, jobs, managed environments and plain operations. No data actions, no `listSecrets`, no `delete`, no `jobs/write`: the deploy passes the new image to the job per run, when starting it (check `az containerapp job start` supports that).
4. **(Done 2026-12-13) GitHub (user, github.com).** Environment `production`, deployments only from branch `main`, no reviewers or wait timer; environment variables `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID` (user reported; values not seen by Claude).
5. **Workflow (Claude):** merged as pull request 8 on 2026-12-14; first run is Actions run 49337001801.
   - Attempt 1 failed at the Azure sign-in (AADSTS7002138, case mismatch). Recreating with "Other issuer" put the issuer address in the subject (AADSTS700213). Fixed by the user in Cloud Shell with `az identity federated-credential update --subject ...`; `list` then showed issuer, subject and audience exactly right.
   - Attempt 3 (16:53 UTC): **sign-in works, and `job start` works with the custom role.** The migration run failed in about 30 s, and the script stopped before `az containerapp update` (the live home page still loads). Likely cause, not confirmed because logs aren't saved: `job start --image` builds a new container for the run, dropping the job's stored command and environment.
   - Fix on branch `1.8d-first-deploy`, not yet committed: `scripts/deploy.sh` now passes the command, CPU, memory and every environment variable on each run, with `DATABASE_URL=secretref:migration-database-url`. Real `az` 2.94.1 rejects `--args ... --noinput` ("unrecognized arguments"), so the new `accounts/management/commands/migrate_for_deploy.py` runs migrate with `interactive=False` and needs no dash. Checked: 92 tests pass (2 new), ruff clean, the fake-`az` tests pass both paths, and real `az` parses the script's exact call (stops only at "az login").
   - Next: commit, pull request, merge, and watch the new run. Still unproven: whether `az containerapp update` needs `listSecrets`, and the revision field names.
6. **Idle timer:** stays at the default 5 minutes (user decision, 2026-12-14; D5 in the roadmap). Nothing to do.
7. **Done when:** a merge deploys; and a failed migration leaves the old version running. To test that, the user temporarily changes the job's command to one that fails, reruns the deploy and the app stays on the old revision, then changes it back. No test hook in the code.

OIDC values stay placeholders until 1.8e, so sign-in won't work on Azure yet. The app uses Neon's direct address. If it ever uses the pooled one, set `DISABLE_SERVER_SIDE_CURSORS = True`.

For one-off commands against Neon, use the git-ignored `.env.neon-owner` (owner, direct) and `.env.neon-app` (`bespoke_app`, direct) with the image, for example `docker run --rm --env-file .env.neon-app bespoke-library python manage.py check_database_role`. Never read or print those files. Set real Neon passwords with Neon's Reset password (Branches > Primary > Roles & Databases), never with SQL: Neon keeps SQL text, passwords included.

## Waiting on the user

- [ ] Optional: delete the merged branches on GitHub (1.1 to 1.8b, and `1.8c-azure`). `throwaway-failing-test` is gone (`git ls-remote`, 2026-12-13).
- [ ] Optional: `manage.py flush` clears the two local test accounts.
- [ ] For 1.8d: the portal steps in Next step, sign-in fixed; the migration run needs the fix on `1.8d-first-deploy` (see Next step).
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
- `gh` is installed (2026-12-14) at `C:\Program Files\GitHub CLI\gh.exe` and signed in, but wasn't on the shell's PATH; call it by full path if `gh` isn't found.

## Recent sessions

Newest first, 5 at most.

- **2026-12-14:** User kept the 5-minute idle timer (D5 updated). Wrote the 1.8d deploy job and `scripts/deploy.sh`, and tested its decisions with a fake `az`; a bug that ended the success path early was found and fixed. Not run on Azure yet.
- **2026-12-13:** Confirmed `throwaway-failing-test` is gone. User finished the Container App (secrets, environment variables, scale). Checked the live home page, admin styles and sleep from here, and ticked 1.8c. Found the idle-timer setting (`cooldownPeriod`); the user moved it to 1.8d. User merged pull request 7. Started 1.8d on `1.8d-deploy`; the user chose an Azure migration job and a custom role. User created the migration job (ran successfully once the edit was applied), the managed identity with its federated credential, the custom role, and the `production` GitHub environment.
- **2026-12-11 (3):** User merged 1.8b (pull request 5). Set the Azure budget. User approved a public ghcr.io image; added `publish-image.yml`, merged as pull request 6, and checked its first run and an anonymous pull. User created the Container App (part 1). Stopped partway through part 2.
- **2026-12-11 (2):** Ticked 1.8a and 1.8b: required `Container image` for `main`, moved the region west, created Neon with the limited `bespoke_app` role and ran migrations there.
- **2026-12-11 (1):** Ticked 1.2, 1.3, 1.5, 1.6 and 1.7; built sign-in for 1.4 (Google works); protected `main`; split 1.8 and built the container.
