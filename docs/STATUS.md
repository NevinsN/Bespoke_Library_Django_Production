# Current status

Claude keeps this file up to date. It describes **now**; the plan is in [LAUNCH_ROADMAP.md](LAUNCH_ROADMAP.md).

**Last updated:** 2026-12-21

## Now

- **Phase:** 2, Private reading. **Exit gate 1 passed 2026-12-16**, and all of Phase 1 is done. Phase 0 closed 2026-12-10.
- **Done in Phase 1:** everything, each checked against its "Done when" (how is in this file's Git history). Exit gate 1: login tokens checked on the live site (scripts see only the CSRF cookie, browser storage empty, session cookie HttpOnly with an ID only); the user accepts the 22 to 30 s wake-up and would pay for always-on at real production levels.
- **Azure billing:** the subscription is a "Microsoft Azure Plan" (pay-as-you-go), with no spending limit, so charges would be real.
- **2.1, content models: merged (pull request 20, `8a8e4ba`) and deployed 2026-12-17** by run 50142865021, revision `bespoke-library--0000020`. Checked afterwards on Neon as `bespoke_app`, read-only: migrations 0001 to 0003 applied; columns, constraints, indexes and trigger identical to local; the merged code reads all five tables (empty) and does user, identity and session lookups with server-side binding. By the grants, `bespoke_app` has only row rights and `bespoke_backup` only SELECT on them; no write was tried live. Home page, admin redirect and HTTPS redirect checked. **Post-deploy nightly backup succeeded** (run `50337221363`, 2026-12-18 16:22 UTC).
- **Sign-in cancel & expiry fix:** merged (pull request 21, `41cfd64`) and deployed 2026-12-21 (run `50837079889`, `success`). On `/sign-in/username/`, the pending session cookie expires on browser close (`set_expiry(0)`, restored on login), and **Cancel** (`POST /sign-in/cancel/`) flushes pending state and ends the provider's session.
- **2.2, seed data & 2.3, access module: built and ticked 2026-12-21 on `2.2-seed-data`.** `access` app adds `Grant` (DB rules: exactly one target, known role, draft reader-only, one active grant per user per target) and `access/policy.py` (single role/action policy + `visible_to`/`listed_for` querysets using `series__manuscripts=book` / `series__isnull=False`). `seed_data` creates 6 users, 3 series (shared name + `"Standalone"`), 7 manuscripts, 8 drafts, 12 chapters, 13 revisions and 6 grants (series, standalone book, `"Standalone"` series, draft, co-author, revoked). Verified locally: `ruff`, `makemigrations --check`, 210 tests passing (every access-table cell at all 3 levels, standalone isolation, overrides), local `migrate` (`access.0001_initial`) and `seed_data` twice cleanly.
- **Branch:** `2.2-seed-data`, from `main` at `41cfd64`. `2.1-deploy-status` and `2.1-content-models` are merged. The local `1.8f-tick` branch has no commits of its own and isn't needed.

## What exists

- `uv` manages Python 3.12 and dependencies (`pyproject.toml`, `uv.lock`). Run things with `uv run ...`; on this PC `uv` is installed as a Python module, so use `python -m uv run ...` if `uv` isn't on PATH.
- Packages: Django 6.1, `psycopg` 3, Authlib with `requests`, Gunicorn, WhiteNoise and `certifi`. Dev only: `ruff` (with security checks on), `pytest`, `pytest-django` and `python-dotenv`.
- `config/settings/`: `base`, `development` (default for `manage.py`), `test` (used by `pytest`), `production` (default for `wsgi.py` and `asgi.py`).
- `docker-compose.yml`: Postgres 18 on `127.0.0.1:5433` (5432 is taken on this PC). `config/database.py` refuses non-local databases in development and tests. Copy `.env.example` to `.env`.
- `README.md` has the setup steps, and `docs/SIGN_IN_SETUP.md` the Auth0 ones. `tests/` has 210 tests. `.github/workflows/checks.yml` runs them on pull requests.
- Sign-in: `accounts/oidc.py` (Authlib), `accounts/views.py`, `accounts/forms.py` (reserved usernames), plain unstyled pages in `templates/`. An account is created only once a username is chosen; pending username selection uses a browser-session cookie (`set_expiry(0)`) and has a **Cancel** button (`POST /sign-in/cancel/`) that drops pending state and ends the provider's session too. No login token is stored, even on the server; sign-out uses Auth0's session ID (`sid`) instead.
- `Bespoke_Logo_Standin.jpeg` in the repo root is just a logo (currently unreferenced).
- Admin: `accounts/admin_site.py` replaces Django's login, logout and password pages. Signed-in people who aren't admins get a 404. `config/apps.py` switches it on.
- `accounts` app: `User`, `Identity`, the `set_role` command, and `SessionBackend`, which loads signed-in users but can't check passwords. `is_staff` means admin, with full rights in the Django admin; there are no per-user permissions.
- Private by default: `LoginRequiredMiddleware`, with `@login_not_required` on public views and the approved list in `tests/test_private_by_default.py`. `SuspendedUserMiddleware` shows suspended people one page. `REST_FRAMEWORK` in `base.py` already requires sign-in, but **REST Framework isn't installed yet**, so test that setting when it is.
- `library` app: `Series`, `Manuscript`, `Draft`, `Chapter`, `ChapterRevision`, and `seed_data` command (local DB only, idempotent). `visible_to(user)` (and `Chapter.objects.listed_for(user)`) delegate to `access/policy.py`. `library/migrations/0002_database_rules.py` holds three rules as SQL (same owner, own revision, never edited), which `makemigrations` can't see. Create revisions with `create()`, not `bulk_create`, so `word_count` is set. An empty `Manuscript.series` means standalone, and no series name is special: look series up from the book, never with `filter(series=book.series)`.
- `access` app (added to `.dockerignore`): `Grant` (`access/migrations/0001_initial.py`) and `access/policy.py` (`Role`, `Action`, `role_for`, `can`, `can_read_chapter`, `visible_*`, `listed_chapters`). Admins see only upcoming titles (not private text) until task 5.1 adds logged reasons.
- **No `GeneratedField`s:** Django's deployment check then needs a database, and the container check has none (found 2026-12-17).
- `config/database.py` turns on server-side binding everywhere. Production adds to those `OPTIONS`; don't replace them.
- Never edit a committed migration such as `0001_initial.py`; add new ones.
- Container: `Dockerfile` (Gunicorn, 1 process with 8 threads, no access log because addresses can include invite links), WhiteNoise for static files, and `.dockerignore`, which lists what to include, so **new apps must be added there**. Production logs only warnings and errors, through `config/logs.py`, which removes the rows database errors quote.
- Neon: `scripts/neon-app-role.sql` made the limited `bespoke_app` role. `check_database_role` proves a database user can read tables but can't create, change, empty or drop them.
- `.github/workflows/publish-image.yml` ("Publish and deploy"): after each merge to `main`, the `publish` job builds the image, runs `scripts/check-container.sh` and pushes `ghcr.io/nevinsn/bespoke-library` tagged with the commit and `main`. The `deploy` job (environment `production`, `azure/login` v3.1.0 pinned by commit, no stored password) runs `scripts/deploy.sh`: starts the migration job with the commit's image for that run only, waits for `Succeeded`, then `az containerapp update --image`, waits until the latest revision is the latest ready one, and checks the home page. Working since run 49342826688 (2026-12-14).
- Browser protections: `config/csp.py` builds the Content Security Policy for every environment (no inline or outside scripts or styles, so use files in `static/`). HTTPS, HSTS and `__Host-` cookies are in `production.py` only.
- Backups (`docs/BACKUP_SETUP.md`): `backup.yml` nightly at 10:23 UTC dumps as read-only `bespoke_backup`, encrypts with age v1.3.1 (built by `go install`; the key is post-quantum, `age1pq1`) and uploads to R2 bucket `bespoke-library-backups` (daily 7 days, weekly 28, 7-day lock; card on file with a usage alert). Secrets in GitHub environment `backups` (main only). The private key is with the user only. `scripts/restore_backup.py` restores into the local database and checks the key first.
- Uptime: `uptime.yml` loads the live home page every 6 hours and records the wake-up time; a failure emails the user. Repo variable `SITE_URL` is `https://bespoke.nicholasnevins.com` (set 2026-12-17; run 50099168500 passed and its log shows that address). No error tracker yet, by decision (roadmap 1.10). Both scheduled workflows go silent if GitHub pauses them after 60 quiet days.

## Next step

1. Confirm live Google/Microsoft sign-in worked on `bespoke.nicholasnevins.com` (and optionally test the new Cancel button live, now deployed by run `50837079889`).
2. Open and merge a PR for `2.2-seed-data` (tasks 2.2 and 2.3) once checks pass; after deploy, check `bespoke_app` and `bespoke_backup` grants on `access_grant`.
3. Then **2.4 (invites)** — remember: keep invite tokens out of logged URLs (`Watch for` below).

Live address: `https://bespoke.nicholasnevins.com` (Azure's own address still answers, but sign-in there no longer works). Sign-in goes through `https://login.bespoke.nicholasnevins.com`. Bespoke_Admin is admin and author (`set_role`, 2026-12-16). Microsoft's client secret in Entra expires; the user was asked to put the date in their calendar.

The app is `bespoke-library` in resource group `bespoke-library`, environment `bespoke-library-env`, all West US 2, Azure address `https://bespoke-library.salmondune-67f9961e.westus2.azurecontainerapps.io`, custom domain `bespoke.nicholasnevins.com` (managed certificate), ¼ CPU, 0.5 Gi, ingress on port 8000 (HTTPS only), scale 0 to 1, default 5-minute idle timer. Each merge to `main` deploys the commit's image. Secrets: `secret-key`, `database-url` (`bespoke_app`, direct) and `oidc-client-secret` (the production Auth0 application's). **After changing any secret, restart the active revision**: secret changes don't make a new revision, so the app keeps the old value. Migration job `bespoke-library-migrate` holds secret `migration-database-url` (owner, direct); the deploy passes it the command and settings on each run. GitHub's identity `bespoke-library-deploy` has the custom role `Bespoke Library deployer` (17 actions, no secret reading). Portal gotcha: on a job's Containers page, the side panel's Save only makes a draft; the toolbar's **Apply** stores it.

The app uses Neon's direct address. If it ever uses the pooled one, set `DISABLE_SERVER_SIDE_CURSORS = True`.

For one-off commands against Neon, use the git-ignored `.env.neon-owner` (owner, direct) and `.env.neon-app` (`bespoke_app`, direct) with the image (build it from current `main` first: a stale local `bespoke-library` image lacks newer code and settings; on Windows `manage.py shell` ignores piped scripts, so use `-c` outside the container), for example `docker run --rm --env-file .env.neon-app bespoke-library python manage.py check_database_role`. Never read or print those files. Set real Neon passwords with Neon's Reset password (Branches > Primary > Roles & Databases), never with SQL: Neon keeps SQL text, passwords included.

## Waiting on the user

- [ ] Optional: remove the Azure address from `CSRF_TRUSTED_ORIGINS` and `ALLOWED_HOSTS`, since sign-in no longer works there. **Not from `ALLOWED_HOSTS` until `scripts/deploy.sh` is changed:** its last step loads the Azure address (`ingress.fqdn`), so every deploy would report failure after the app had already been updated.
- [ ] Optional: delete the merged branches on GitHub: all 23 besides `main` are merged (`git ls-remote` and ancestry, 2026-12-17).
- [ ] Before readers come: if Google's app is still "Testing", decide whether to publish it (basic sign-in scopes usually need no review).

## Watch for

- **In 2.4:** when a page crashes, `django.request` logs its address, so an invite link's token would reach the live logs. Keep tokens out of logged addresses, and test it.
- **Scheduled runs start hours late:** the first nightly backup was due 10:23 UTC and succeeded at 16:42 on 2026-12-17 (run 50104418551); uptime runs lag about 6 hours too. Don't call one missed the same morning.
- **Certificate renewal:** the site's managed certificate expires 2027-06-16. Check in late May 2027 that Azure renewed it, since Microsoft doesn't say whether a sleeping app can renew.
- **Proxy header:** `SECURE_PROXY_SSL_HEADER` is set. Microsoft's docs say Container Apps overwrites `X-Forwarded-Proto`, which makes that safe (read 2026-12-11); check again before using any other host. Default health probes are TCP, so they aren't affected by the HTTPS redirect. An HTTP probe would be.
- **Oracle:** if the stopped instance is restarted, the old API may start with it and be reachable by IP; disable its services first. Why it stopped is unknown, and the user has no dashboard access for now; find out before choosing it as the fallback host.

## Outside the repo

| Thing | State | How we know |
|---|---|---|
| Old repo | Private, no forks | Checked with no login; forks reported by user, 2026-12-10 |
| Flask snapshot repo | Public, one commit | Checked with no login, 2026-12-10 |
| This repo on GitHub | Public; secret scanning and push protection on | Settings reported by user, 2026-12-10 |
| Rules for `main` | Pull request required; `Lint and tests`, `Dependency vulnerabilities` and `Container image` required; no force pushes or deletion | Checked through GitHub's API, 2026-12-11 |
| Old API | Doesn't answer; its custom domain has no DNS record. The Oracle instance exists but is stopped; it also ran other projects | DNS checked 2026-12-10; Oracle reported by user |
| Old hosting | Render suspended, Railway empty; old frontend not loading (no DNS, 404); deploy-on-push in the old repo disabled | User and checks, 2026-12-10 |
| Old Cosmos DB and Postgres | Not backed up, by decision; Cosmos to be deleted in 4.8, Postgres may be on the stopped Oracle instance | User decision, 2026-12-10 |
| Auth0 (one tenant, development and production applications), Google and Microsoft (Entra app registration) | Working; passwords are off | Sign-in reported by user 2026-12-15; live login page checked 2026-12-15 |
| New Neon and Azure setup | Neon project in AWS Oregon, Postgres 18, with the limited `bespoke_app` role; migrations applied. Azure: Microsoft Azure Plan, active, Container App `bespoke-library` in West US 2, running with secrets, scale 0 to 1 (home page checked 2026-12-13), monthly budget with alerts (amount as suggested, $1, assumed); existing items are the old Static Web App (Global) and a shared dashboard (West US 2) | User, 2026-12-11 |
| Cloudflare R2 and GitHub `backups` environment | Bucket with lifecycle and lock rules, bucket-only token, card on file with a usage alert; environment secrets and variables set | User, 2026-12-16; environment checked through GitHub's API |

## Known problems

- **A default Postgres (local Docker, or a fallback host) logs the first 64 or so characters of each value in a refused row.** Neon doesn't: read as `bespoke_app` on 2026-12-17, `log_min_error_statement = panic`, `log_error_verbosity = terse`, parameters on error off. Those are Neon's to change. Server-side binding keeps text out of the SQL itself (checked locally with 5,000-word failed saves, and on Neon with a read-only query). Use only invented text locally.
- The local `bespoke` database has `library` 0001 to 0003 and `access` 0001 (0001 applied 2026-12-21, seeded with `seed_data`). **Don't edit an applied migration, even uncommitted: add another.**
- Tools the user needs must be installed from their own terminal: anything Claude installs into AppData from the desktop app is visible only to the app.
- `manage.py check --database default` **doesn't connect to Postgres**, so it proved nothing when 1.2 was checked with it. The tests and migrations did connect. Use `migrate --check` instead.
- `gh` is installed (2026-12-14) at `C:\Program Files\GitHub CLI\gh.exe` and signed in, but wasn't on the shell's PATH; call it by full path if `gh` isn't found.

## Recent sessions

Newest first, 5 at most.

- **2026-12-21:** Confirmed nightly backup `50337221363` succeeded. Flushed local database, noted `Bespoke_Logo_Standin.jpeg` is a logo, merged PR #21 (Cancel button & browser-close expiry; deployed by run `50837079889`). Built and ticked **2.2** (`seed_data`) and **2.3** (`access` app with `Grant` + `policy.py`, `visible_to`/`listed_for` querysets); 210 tests passing, local DB migrated and seeded twice.
- **2026-12-17:** Set `SITE_URL` (user's request). Found that `deploy.sh` depends on the Azure address. First scheduled backup ran. Built 2.1, with a log filter after finding that database errors quote manuscript text. User decisions: D7 (one book table, optional series, no special names; hence migration 0003) and server-side binding. The user merged 2.1; deploy and Neon tables checked.
- **2026-12-16 (2):** User bought `nicholasnevins.com` (Cloudflare DNS). Site moved to `bespoke.nicholasnevins.com` (Azure managed certificate, Pending for 25+ minutes), Auth0 custom domain `login.bespoke.nicholasnevins.com`, issuer switched. Deleted the 3 live test accounts (user's choice); the user signed in with Google and Microsoft; Bespoke_Admin made admin and author. HSTS raised to a year (pull request 19, checked live); 1.8f and 1.8 ticked.
- **2026-12-16:** Account picker checked (pull request 11). 1.9 backups built and set up (pull requests 12, 14, 15): R2, a post-quantum age key, read-only Neon role; first run restored locally (3 users) and signed in to. 1.10 uptime check (16, 17); error tracker deferred. Exit gate 1 passed after checking browser storage on the live site; Phase 2 begins.
