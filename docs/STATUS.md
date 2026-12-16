# Current status

Claude keeps this file up to date. It describes **now**; the plan is in [LAUNCH_ROADMAP.md](LAUNCH_ROADMAP.md).

**Last updated:** 2026-12-16

## Now

- **Phase:** 1, A secure skeleton, live on Azure. Phase 0 closed on 2026-12-10 (0.3, backups, dropped by the user).
- **Done in Phase 1:** 1.1 to 1.7, 1.8a to 1.8e, each checked against its "Done when" (how is in this file's Git history). 1.4 and 1.8e ticked 2026-12-15: Google and Microsoft sign-in, a username and sign-out work on the live site through the production Auth0 application (user reported); the live sign-in page names that application and offers only Google and Microsoft, no password (checked). Exit gate 1's first item is ticked.
- **Azure billing:** the subscription is a "Microsoft Azure Plan" (pay-as-you-go), with no spending limit, so charges would be real.
- **Blocked:** 1.8f (address and Auth0 custom domain) waits for `nicholasnevins.org` to be renewed; due before any reader is invited. 1.8 stays unticked until then.
- **Branch:** `1.9-backup-setup`, from `main` after pull request 12 (the 1.9 backup code) was merged; its deploy run 49833370880 was in progress, not yet checked.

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
- `.github/workflows/publish-image.yml` ("Publish and deploy"): after each merge to `main`, the `publish` job builds the image, runs `scripts/check-container.sh` and pushes `ghcr.io/nevinsn/bespoke-library` tagged with the commit and `main`. The `deploy` job (environment `production`, `azure/login` v3.1.0 pinned by commit, no stored password) runs `scripts/deploy.sh`: starts the migration job with the commit's image for that run only, waits for `Succeeded`, then `az containerapp update --image`, waits until the latest revision is the latest ready one, and checks the home page. Working since run 49342826688 (2026-12-14).
- Browser protections: `config/csp.py` builds the Content Security Policy for every environment (no inline or outside scripts or styles, so use files in `static/`). HTTPS, HSTS and `__Host-` cookies are in `production.py` only.

## Next step

**1.9 Backups in progress (code merged as pull request 12 on 2026-12-16; not run on Neon, R2 or GitHub yet). The nightly run fails until the `backups` environment exists, emailing each night.** User chose Cloudflare R2 and GitHub failure emails only (roadmap D4 and 1.9). Files: `scripts/neon-backup-role.sql` (read-only `bespoke_backup`, sessions read-only by default), `scripts/backup.sh` (pg_dump in `postgres:18` piped into `age`, `aws s3api put-object` to `daily/`, and `weekly/` on Sundays UTC or when asked), `.github/workflows/backup.yml` (10:23 UTC nightly plus manual, environment `backups`), `scripts/restore_backup.py` (replaces the local database), `check_database_role --read-only`, and `docs/BACKUP_SETUP.md` (the user's steps). Retention is R2 lifecycle rules (daily 7 days, weekly 28), so no key ever needs to delete. **Checked locally:** the role SQL made a role that `check_database_role --read-only` passed; `backup.sh` dumped as that role (sign-in sessions left out) and `restore_backup.py` restored it (2 users, `migrate --check` clean), with stand-ins for `age` and `aws`; 94 tests and ruff pass. **Not checked:** real `age` encryption, the R2 upload and its checksum settings, the workflow on GitHub. The local test role was dropped; a pre-test copy of local data was kept in the session scratchpad only.

1. **In progress 2026-12-16:** `docs/BACKUP_SETUP.md` section 1 (R2). Done (user reported): card added for R2 (pay-as-you-go, so charges above free limits are possible), bucket `bespoke-library-backups` created (Standard class), usage alert set, lifecycle rules `daily/` 7 days and `weekly/` 28 days, bucket lock 7 days on the whole bucket, Account API token `bespoke-library-backup-upload` (Object Read & Write, this bucket only) saved in the password manager. Section 1 done. Section 2 done (user reported): the key is post-quantum (`age1pq1`), which Ubuntu/Debian age 1.2.1 can't encrypt to (checked in a container); the workflow now builds age v1.3.1 with `go install` (checked: encrypts to the user's public key, round trip works). That workflow change needs a pull request merged before the first run. Section 3 done: `bespoke_backup` made on Neon with the SQL file and its password reset (user reported); `check_database_role --read-only` printed three `ok:` lines from the user's terminal against Neon (output pasted by the user). Section 4 done: environment `backups` checked through GitHub's API (main-only branch policy; secrets `BACKUP_DATABASE_URL`, `R2_ENDPOINT`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY` present; variables `BACKUP_AGE_RECIPIENT` 1,959 characters starting `age1pq1`, `R2_BUCKET` 23 characters). Private key stored offline (user reported). **Next:** commit the age v1.3.1 fix on this branch when asked (`1.9 Build age v1.3.1 for the post-quantum backup key`), merge, then section 5: run the workflow by hand with weekly ticked.
2. Section 5: run the workflow by hand with weekly ticked; check both files in R2. Then the user restores one to this PC and signs in. **That is 1.9's Done when**, and exit gate 1's "A backup has been restored".

Live address: `https://bespoke-library.salmondune-67f9961e.westus2.azurecontainerapps.io`. Every `Identity` made there now is test data, deleted in 1.8f when the issuer changes. Microsoft's client secret in Entra expires; the user was asked to put the date in their calendar.

The app is `bespoke-library` in resource group `bespoke-library`, environment `bespoke-library-env`, all West US 2, at `https://bespoke-library.salmondune-67f9961e.westus2.azurecontainerapps.io`, ¼ CPU, 0.5 Gi, ingress on port 8000 (HTTPS only), scale 0 to 1, default 5-minute idle timer. Each merge to `main` deploys the commit's image. Secrets: `secret-key`, `database-url` (`bespoke_app`, direct) and `oidc-client-secret` (the production Auth0 application's). **After changing any secret, restart the active revision**: secret changes don't make a new revision, so the app keeps the old value. Migration job `bespoke-library-migrate` holds secret `migration-database-url` (owner, direct); the deploy passes it the command and settings on each run. GitHub's identity `bespoke-library-deploy` has the custom role `Bespoke Library deployer` (17 actions, no secret reading). Portal gotcha: on a job's Containers page, the side panel's Save only makes a draft; the toolbar's **Apply** stores it.

The app uses Neon's direct address. If it ever uses the pooled one, set `DISABLE_SERVER_SIDE_CURSORS = True`.

For one-off commands against Neon, use the git-ignored `.env.neon-owner` (owner, direct) and `.env.neon-app` (`bespoke_app`, direct) with the image, for example `docker run --rm --env-file .env.neon-app bespoke-library python manage.py check_database_role`. Never read or print those files. Set real Neon passwords with Neon's Reset password (Branches > Primary > Roles & Databases), never with SQL: Neon keeps SQL text, passwords included.

## Waiting on the user

- [ ] Optional: delete the merged branches on GitHub (1.1 to 1.8b, and `1.8c-azure`). `throwaway-failing-test` is gone (`git ls-remote`, 2026-12-13).
- [ ] Optional: `manage.py flush` clears the two local test accounts.
- [ ] Before readers come: if Google's app is still "Testing", decide whether to publish it (basic sign-in scopes usually need no review).
- [ ] Check that the development Auth0 application allows only `localhost` addresses again (asked 2026-12-15, not confirmed).
- [ ] For 1.8f: renew `nicholasnevins.org` (costs money) before any reader is invited; Cloudflare may still hold `bespoke` records from the attempt.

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
| Auth0 (one tenant, development and production applications), Google and Microsoft (Entra app registration) | Working; passwords are off | Sign-in reported by user 2026-12-15; live login page checked 2026-12-15 |
| New Neon and Azure setup | Neon project in AWS Oregon, Postgres 18, with the limited `bespoke_app` role; migrations applied. Azure: Microsoft Azure Plan, active, Container App `bespoke-library` in West US 2, running with secrets, scale 0 to 1 (home page checked 2026-12-13), monthly budget with alerts (amount as suggested, $1, assumed); existing items are the old Static Web App (Global) and a shared dashboard (West US 2) | User, 2026-12-11 |

## Known problems

- Tools the user needs must be installed from their own terminal: anything Claude installs into AppData from the desktop app is visible only to the app.
- `manage.py check --database default` **doesn't connect to Postgres**, so it proved nothing when 1.2 was checked with it. The tests and migrations did connect. Use `migrate --check` instead.
- `gh` is installed (2026-12-14) at `C:\Program Files\GitHub CLI\gh.exe` and signed in, but wasn't on the shell's PATH; call it by full path if `gh` isn't found.

## Recent sessions

Newest first, 5 at most.

- **2026-12-16:** User ran the account-picker script (both connections set), checked "Choose an account" live for Google and Microsoft, and deleted the API Explorer application. Added section 6 to `docs/SIGN_IN_SETUP.md`. Not committed yet.
- **2026-12-15:** User created the production Auth0 application and set its values in Azure. Two snags: the user was first signed in to Auth0 with another email, so the app was in a different tenant (Google `redirect_uri_mismatch`); then the new secret needed a revision restart. Then the production application, with its own secret (another restart), and Microsoft through an Entra app registration. Google and Microsoft sign-in work live; 1.4 and 1.8e ticked. Wrote the account-picker script; paused before the user ran it. Both gotchas added to `docs/SIGN_IN_SETUP.md`.

- **2026-12-14 (3):** Failed-migration test passed (broken secret, deploy stopped before updating the app, secret restored). 1.8d ticked, merged as pull request 10, deployed as revision `0000004`. Started 1.8e: user chose an Auth0 custom domain and `bespoke.nicholasnevins.org`, then found the domain had expired, so the roadmap split off 1.8f. Stopped before creating the production Auth0 application; the walkthrough is Next step 1 to 4.
- **2026-12-14 (1):** User kept the 5-minute idle timer (D5 updated). Wrote the 1.8d deploy job and `scripts/deploy.sh`, and tested its decisions with a fake `az`; a bug that ended the success path early was found and fixed. Not run on Azure yet.
- **2026-12-13:** Confirmed `throwaway-failing-test` is gone. User finished the Container App (secrets, environment variables, scale). Checked the live home page, admin styles and sleep from here, and ticked 1.8c. Found the idle-timer setting (`cooldownPeriod`); the user moved it to 1.8d. User merged pull request 7. Started 1.8d on `1.8d-deploy`; the user chose an Azure migration job and a custom role. User created the migration job (ran successfully once the edit was applied), the managed identity with its federated credential, the custom role, and the `production` GitHub environment.