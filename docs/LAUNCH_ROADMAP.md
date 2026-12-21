# Bespoke Library: Rebuild and Launch Roadmap

This is the working plan for rebuilding Bespoke Library in Django and taking it to a public launch. Work through it top to bottom. Each phase ends with an exit gate, and the next phase doesn't start until the gate passes.

- **Version:** 2 (2026-12-10). Replaces the plan to repair the Flask app.
- **Status:** Final. Change it through the [change log](#change-log) as things are learned.
- **Where we are:** Phase 2. Exit gate 0 passed on 2026-12-10, exit gate 1 on 2026-12-16. Phase 1 is complete, 1.8f included.

## Contents

1. [What we are building](#1-what-we-are-building)
2. [How to use this document](#2-how-to-use-this-document)
3. [Decisions](#3-decisions)
4. [Architecture](#4-architecture)
5. [The plan at a glance](#5-the-plan-at-a-glance)
6. [Phase 0: Retire the old app safely](#phase-0-retire-the-old-app-safely)
7. [Phase 1: A secure skeleton, live on Azure](#phase-1-a-secure-skeleton-live-on-azure)
8. [Phase 2: Private reading](#phase-2-private-reading)
9. [Phase 3: The Author Studio](#phase-3-the-author-studio)
10. [Phase 4: Feedback and revision](#phase-4-feedback-and-revision)
11. [Phase 5: Ready for invited authors](#phase-5-ready-for-invited-authors)
12. [Phase 6: Ready for the public](#phase-6-ready-for-the-public)
13. [Reference: data model](#reference-data-model)
14. [Reference: access rules](#reference-access-rules)
15. [Reference: manuscript protection](#reference-manuscript-protection)
16. [Reference: security rules](#reference-security-rules)
17. [Reference: lessons from the old app](#reference-lessons-from-the-old-app)
18. [Reference: settings and secrets](#reference-settings-and-secrets)
19. [Reference: staying free](#reference-staying-free)
20. [Runbooks](#runbooks)
21. [Scaling: what to change, and when](#scaling-what-to-change-and-when)
22. [Not doing yet](#not-doing-yet)

---

## 1. What we are building

**A private beta-reading platform for novelists.** An author shares an unfinished manuscript with chosen readers, gets feedback tied to specific passages, revises, and shares the next draft.

Two promises set it apart:
1. **Feedback in context.** Every comment leads back to the passage it's about.
2. **Know who has your work.** Authors can see who opened what and when, remove anyone instantly, and have a way to trace a leak.

It's mainly for one author today and must be able to grow. There are three launch levels, and each is a complete, usable product:

| Level | Who uses it | Requires |
|---|---|---|
| **A. Personal** | You and readers you invite | Phases 0–4 |
| **B. Invited authors** | A few authors you approve, and their readers | Phase 5 |
| **C. Public** | Anyone can apply | Phase 6 |

**The test for any new work:** does it help an author share, get feedback, revise or share again, or does it protect their work? If not, it waits.

**What we don't promise:** that leaks are impossible. Anyone who can read a page can photograph it. We limit access, discourage leaks and improve the chance of tracing them.

## 2. How to use this document

Tasks have IDs such as `2.3`. Use them in branch names and commits. Tick a box when its "Done when" is true, not when the code is written.

**Where we are day to day** is in [STATUS.md](STATUS.md): what's in progress, what's next and what's blocked. Claude reads it at the start of each session and keeps it current.

**Size:** **S** is a sitting, **M** is a few sittings, **L** should be split up before you start.

**Rules for every change**
1. Work on a branch. `main` is what's live.
2. Anything that touches access, login or manuscripts has a test in the same pull request.
3. Change the database only through Django migrations.
4. If a rule in a Reference section changes, change it here first, then in tests, then in code.

## 3. Decisions

### Settled

| Choice | Decision | Why |
|---|---|---|
| Approach | Rebuild from scratch | Few users, nothing to keep, and a chance to learn Django |
| Code | Rebuild in a new **public** repo with a clean history; the old repo stays private | The rebuild doubles as a portfolio piece |
| Old data | Discard; re-upload manuscripts | Confirmed that little would be lost |
| Backend | Django 6.1, then 6.2 LTS (due April 2027) | Built-in migrations, admin, sessions and form protection |
| Frontend | Django pages, plus React and TypeScript for interactive screens | React where it helps, without needing an API for every page |
| Login | Auth0, through standard OpenID Connect | More ready-made sign-in options than Entra External ID, and it can be swapped later |
| Passwords | None, in our app or in our Auth0 account | People sign in with an account they already have |
| Database | Postgres on Neon's free plan | Fits the data; free without a time limit |
| Hosting | One container on Azure Container Apps | Free at small scale, servers maintained for us, useful at work |
| Fallback host | Oracle VM | Always on, but we'd maintain the server. Find out why the old services stopped before relying on it. |
| Linking logins | "Connected logins": sign in to both | Proves ownership without emailed links |
| Emails | Store as few as possible, encrypted | Security first |
| Downloads | Off by default, per draft | Authors stay in control |

### Numbered decisions

The rest of the plan refers to these by number. D1, D4, D5, D6 and D7 were confirmed by the owner. The others are defaults adopted when the plan was finalized, and can be changed until the task shown.

| # | Question | Decision | Status | Used in |
|---|---|---|---|---|
| **D1** | Which sign-in methods? | Any that don't involve us handling passwords, added in the order below | Confirmed 2026-12-10 | 1.4 |
| **D2** | How long do we keep detailed access history? | 12 months | Default | 2.6 |
| **D3** | Who can open a "public" draft? | Any signed-in user. Anonymous visitors see only a sample chapter (6.12). | Default | 2.3 |
| **D4** | Where do backups go? | Encrypted, in Cloudflare R2 (10 GB-month free). Cloudflare may ask for a card before the first bucket; if so, set a usage alert, since charges above the free limits would be real. | Confirmed 2026-12-16 | 1.9 |
| **D5** | Stay awake on a schedule? | No. Keep Azure's default 5-minute idle timer for now; a slower first page is fine during development. Reconsider a longer one (`cooldownPeriod`) before readers arrive, and review after a month of use. | Confirmed 2026-12-14 | Gate 4 |
| **D6** | Can admins read other authors' private work? | Only after entering a reason, which is logged and shown to the author | Confirmed 2026-12-10 | 5.1 |
| **D7** | How do standalone books work? | A book's series is optional, and a book without one is standalone, shared only by book or draft. Only that link decides it, never a name: no placeholder series, and "Standalone" is an ordinary series name. One book table. The owner converts either way by changing the link, so the book keeps its ID and everything attached. | Confirmed 2026-12-17 | 2.1, 2.3, 2.5, 3.2 |

**Sign-in methods, in order (D1)**

| Method | When | Why then |
|---|---|---|
| Google, Microsoft | 1.4 | Covers most people |
| One-time code by email | 5.12, or sooner if a reader needs it | Works for anyone with an email address, but needs an email-sending service |
| Facebook | 6.14 | Meta requires a privacy policy, and may require a review |
| Apple | 6.14 | Needs a paid Apple developer account, so it breaks the free rule for now |

Adding a method is mostly Auth0 setup. The app treats them all the same.

## 4. Architecture

```
Browser
  │  secure session cookie (no login tokens in the browser)
  ▼
Azure Container Apps: one container
  └─ Django
      ├─ pages: library, reader, invites, profile, settings
      ├─ /studio and feedback: pages that load React
      ├─ /api: JSON for the React screens only
      ├─ /admin: Django admin, locked down
      └─ static files (WhiteNoise)
        │                     │
        ▼                     ▼
  Neon Postgres           Auth0 (sign-in only)

GitHub Actions: tests, builds, deploys, nightly backups
```

### Django apps

| App | Responsible for |
|---|---|
| `accounts` | Users, connected logins, suspension, sign-in and sign-out |
| `library` | Series, manuscripts, drafts, chapters, revisions |
| `access` | Grants, invites, and the **only** code that decides who can see what |
| `reading` | Reader pages, progress, watermarks, access history |
| `feedback` | Comments and their status |
| `studio` | Author screens and their API |
| `operations` | Audit log, scheduled jobs, backup checks |

### Main packages

| Need | Package |
|---|---|
| Database driver | `psycopg` 3 |
| Sign-in | `Authlib` |
| JSON API | Django REST Framework, denying access by default |
| Markdown, then cleaning | `markdown-it-py`, then `nh3` |
| Encrypting fields | `cryptography` (`MultiFernet`, which supports changing keys) |
| Static files | `WhiteNoise` |
| React build | Vite, connected with `django-vite` |
| Word files | `mammoth` to import, `python-docx` to export |
| Tests | `pytest-django`, Playwright |

### Choices that are hard to change later

Get these right in Phase 1:
1. **A custom user model before the first migration.** It has its own UUID and no email field.
2. **Everything points to our user ID**, never to an Auth0 ID.
3. **UUIDs for anything that appears in a URL.** They aren't a substitute for access checks.
4. **Chapters have revisions.** Comments and access history refer to the exact text someone saw.

## 5. The plan at a glance

| Phase | Outcome | Size | Django you'll learn |
|---|---|---|---|
| **0** | Old app saved and offline | S | – |
| **1** | A near-empty but secure app live on Azure, with login, tests and backups | L | Projects, settings, custom users, middleware, deployment |
| **2** | Invited readers can read, and every access is checked and recorded | L | Models, managers, views, templates, admin, testing |
| **3** | You can upload, arrange and publish without the Django admin | L | Forms, transactions, REST Framework, React with Django |
| **4** | Comments in context, and a second draft → **Level A** | M | Queries, aggregation |
| **5** | Leak tracing, Word files, several authors → **Level B** | L | Scheduled commands, encryption, email |
| **6** | Safe, legal and supportable for strangers → **Level C** | L | Performance, caching, hardening |

We deploy in Phase 1, before there are features, so hosting problems show up early and every later phase ships to a real site.

---

## Phase 0: Retire the old app safely

**Goal:** nothing valuable is lost, and the old site, which has known security holes, stays offline.

- [x] **0.1 Save your writing (S).** The site is down, so you can't download from it. Check that you have the original of every manuscript, and open a few to be sure they're complete. If one is missing, recover it from the old database in 0.3.
  - **Done when:** you have a folder with every chapter you'd want to re-upload.

- [x] **0.2 Save the unfinished Flask work (S).** The uncommitted work went to a `legacy-flask` branch in the old repo, and the planning files to a `rebuild` branch until this repo existed.
  - **Done when:** `legacy-flask` is on GitHub and `git status` is clean.

- [x] **0.3 Back up the old databases (S).** **Dropped** on 2026-12-10: the old app had few users, and re-entering its data by hand is easy. The old data is discarded, as already decided.

- [x] **0.4 Keep the old site down (S).** The old app has known security holes, so don't restart it to look around.
  - In the old repo, disable the Azure Static Web Apps deployment workflow first, because any push to its `main`, or pull request into it, can deploy the old frontend.
  - Don't run the old repo's migration workflow. It isn't carried over.
  - The repo also mentions Render and Railway. Check both for a running copy or automatic deploys.
  - In Oracle, note why the services stopped (for example, an idle server reclaimed, an expired trial or a crash). We need to know before using Oracle as the fallback.
  - If the server still exists, make sure the API doesn't start again when it reboots.
  - If the old frontend still loads, replace it with a simple "back soon" page.
  - **Don't delete anything yet.** Deletion is task 4.8.
  - **Done when:** the old API doesn't answer and can't restart by itself.

- [x] **0.5 Make the old repo private (S).** Its history shouldn't be public. **Do this before pushing anything.**
  - Check the fork count first. Making a repo private doesn't affect forks or copies people already have.
  - **Done when:** the repo's page shows "not found" in a private browser window.

- [x] **0.6 Publish the Flask version for your resume (S).** A snapshot with no history, secrets, personal email or live addresses.
  - Create an empty public repo on GitHub, then push one commit that uses your GitHub no-reply email.
  - **Done when:** it opens in a private browser window and your resume links to it.

- [x] **0.7 Create the public rebuild repo (S).** Do this before any Django code is written.
  - Start it empty. **Never push a branch from the old repo to it**, because the old history would go too.
  - Use your GitHub no-reply email from the first commit.
  - Turn on secret scanning and push protection before the first push.
  - Copy in `CLAUDE.md` and `docs/`, first removing anything that shouldn't be public, such as notes about the old repo's history.
  - Never commit manuscripts, not even as test data. Use invented text.
  - **Done when:** a new session opened in that folder can say where we are.

### Exit gate 0
- [x] Manuscripts and old code are saved (old databases deliberately not backed up; see 0.3)
- [x] The old API is offline and will stay that way
- [x] The rebuild repo exists, with a clean history

---

## Phase 1: A secure skeleton, live on Azure

**Goal:** sign in, see your name, sign out, on a real address, with the security foundations in place.

- [x] **1.1 Start the project (S).**
  - Work in the new repo from 0.7. Nothing is copied from the Flask app except by deliberate choice.
  - Create the Django project with separate settings for development, tests and production. Production settings stop with a clear message if anything required is missing.
  - Pin all dependencies with a lock file. Add `ruff` for linting.
  - **Done when:** `python manage.py runserver` shows a page.

- [x] **1.2 Local development (S).**
  - `docker-compose.yml` runs Postgres on the same major version as Neon.
  - Commit an `.env.example` with fake values. Local settings must refuse to connect to a production database.
  - Rewrite the README, which describes a different app.
  - **Done when:** a fresh clone runs by following the README.

- [x] **1.3 Users (M).** Do this **before the first migration**.
  - Build the custom `User` and the `Identity` table from the [data model](#reference-data-model).
  - No passwords are stored and no email field exists.
  - Add a management command to make a user an admin or author.
  - **Done when:** tests show that two identities can belong to one user, and that one identity can't belong to two.

- [x] **1.4 Sign-in (M).**
  - Use Authlib with the Authorization Code flow, PKCE, `state` and `nonce`. **Django** exchanges the code, so no token reaches the browser.
  - Create separate Auth0 applications for development and production.
  - Turn on Google and Microsoft only. Turn **off** Auth0's username-and-password option.
  - Ask for the least information each provider allows. We need an ID, not an email address.
  - Use your own Google and Microsoft keys. Auth0's shared development keys aren't meant for real use.
  - New users choose a username (3–20 letters, numbers or underscores, unique ignoring capitals, with some reserved).
  - Return people to the page they came for, such as an invite link. Only allow addresses on our own site.
  - Sign-out ends both the Django and Auth0 sessions.
  - **Done when:** a new person can open a link, sign in, choose a username and land on that page.

- [x] **1.5 Deny by default (S).**
  - Use Django's `LoginRequiredMiddleware`, so a page is private unless marked public. REST Framework defaults to denying access.
  - Add middleware that blocks suspended users on every request.
  - **Done when:** a test lists every URL and fails if one is public but not on the approved list.

- [x] **1.6 Browser protections (S).** Apply the [security rules](#reference-security-rules): secure cookies, HTTPS only, Content Security Policy and no outside scripts.
  - **Done when:** `manage.py check --deploy` is clean.

- [x] **1.7 Tests on every pull request (S).** GitHub Actions runs linting, tests against real Postgres, a missing-migration check and a dependency vulnerability scan. Protect `main` so they must pass.

- [x] **1.8 Deploy (L).** Split into six parts. Tick this when all six are done.
  - **Done when:** merging to `main` deploys, and you can sign in at your real address.

- [x] **1.8a The container (M).** Needs no accounts.
  - Write a `Dockerfile` that builds static files and runs as a non-root user, with a production web server and WhiteNoise.
  - Connect to the database with `sslmode=verify-full`, which Neon recommends. The current `require` encrypts but doesn't check who is at the other end.
  - Build the image in the pull request checks, so a broken one can't be merged.
  - **Done when:** the image runs on your PC with production settings, and serves the home page and the admin's styles.

- [x] **1.8b The database (S).**
  - Region: west US, which is closer to the owner (owner, 2026-12-11; this replaces central US). Neon in AWS `us-west-2` (Oregon) and Azure West US 2 (Washington), which are close to each other. Readers elsewhere in the US add only one cross-country round trip per request, while app and database stay near each other. Before creating the Container App, check that Azure offers Container Apps in West US 2 on the owner's subscription; if not, use West US 3 (Arizona). Neon's region can't be changed later.
  - Create the Neon project on Postgres 18. Make a limited role for the app with SQL, because roles made in Neon's console get administrator rights.
  - The app uses the limited role. Migrations use the owner role and the direct address, not the pooled one.
  - **Done when:** migrations run, and a test shows the app's role can't change a table.

- [x] **1.8c Azure by hand, once (M).**
  - **Before creating anything else,** set budget alerts at a very low amount. **Alerts warn you; they don't stop charges.**
  - Publish the image to GitHub's registry (ghcr.io) and make the package public (owner, 2026-12-11). Azure can't run an image that's only on your PC.
  - Create the Container App with ¼ CPU, 0.5 GB memory, and **minimum 0 and maximum 1 replica**.
  - Idle timer: moved to 1.8d.
  - Don't save logs to Log Analytics until its cost is checked. The live log stream works without it.
  - **Done when:** the home page loads at the address Azure gives you, and the app goes to sleep when idle.

- [x] **1.8d Deploy on merge (M).**
  - GitHub signs in to Azure through Entra workload identity, so no Azure password is stored: a user-assigned managed identity with a federated credential for this repo's `production` GitHub environment, which only `main` can deploy to (owner, 2026-12-13).
  - That identity gets a **custom role** on the `bespoke-library` resource group: update the app, start and read the migration job, and nothing else. It **can't read secret values**. The built-in Container Apps Contributor role can, so it isn't used (owner, 2026-12-13).
  - Deploy the image by its commit tag, not `main`, so each version is exact and a rollback is just the previous tag.
  - Registry: done early, in 1.8c. `publish-image.yml` pushes each merge to `main` to ghcr.io, public, so Azure pulls it without a password. Azure's own registry costs money.
  - Migrations run as a separate step before the new version starts: a manually triggered **Container Apps job** in Azure runs `migrate` with the new image and the owner role, whose address is a secret kept only in Azure (`MIGRATION_DATABASE_URL` in the settings table; the job passes it to Django as `DATABASE_URL`). GitHub starts the job and waits for it, and updates the app only if it succeeded (owner, 2026-12-13).
  - Idle timer: kept at Azure's default of 5 minutes (owner, 2026-12-14; see D5). Waking took about 23 seconds (2026-12-13). If it changes later, the setting is `template.scale.cooldownPeriod` (seconds), which the portal doesn't offer.
  - **Done when:** merging to `main` deploys, and a failed migration leaves the old version running.
  - Migration settings go to the job on each run: `job start --image` builds a new container for that run, without the job's stored command and environment. `az` can't pass arguments starting with a dash, so the job runs `migrate_for_deploy`.

- [x] **1.8e Production sign-in (M).** On the Azure address for now, because the domain has lapsed (see 1.8f).
  - Create the production Auth0 application and add Microsoft sign-in, which finishes 1.4. Its callback and logout addresses are the Azure address; add the real ones in 1.8f.
  - It uses the tenant's own Auth0 address as the issuer until 1.8f, so every `Identity` made before then is test data, to be deleted when the issuer changes.
  - **Done when:** you can sign in on the live site with Google and with Microsoft.

- [x] **1.8f Your address (M).** Can be done after exit gate 1, but **before any reader is invited** (Phase 2 onwards).
  - **Auth0 custom domain: decided, use one** on a subdomain of the owner's domain, so sign-in shows our name and the issuer stays ours if the provider changes (owner, 2026-12-14). Free, but Auth0 asks for a card to verify. Changing the issuer means deleting the test `Identity` rows from 1.8e.
  - The site's address is `bespoke.nicholasnevins.com`, and Auth0's custom domain is `login.bespoke.nicholasnevins.com`, with DNS at Cloudflare (owner, 2026-12-16; this replaces `nicholasnevins.org`, which had expired). Its records must be **DNS only** (grey cloud), not proxied: Azure's free certificate and Auth0's custom domain both need to see the request themselves.
  - Connect the domain with a CNAME directly to the app. Microsoft says the app must be running when the free certificate is issued and renewed, and doesn't say whether a sleeping app counts. Check that it renews.
  - Add the new addresses to `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS` and the production Auth0 application, and the custom domain's `/login/callback` to the Google and Microsoft clients.
  - Once HTTPS works on the domain, raise `SECURE_HSTS_SECONDS` from an hour to a year. HSTS covers this site only, not its subdomains, and isn't preloaded (owner, 2026-12-16).
  - **Done when:** you can sign in at your real address with Google and with Microsoft, through the Auth0 custom domain.

- [x] **1.9 Backups (M).** Neon's free plan keeps only a few hours of history.
  - A nightly job dumps the database, **encrypts it before it leaves the job**, and stores it outside Neon (D4). Keep 7 daily and 4 weekly copies.
  - The decryption key is kept offline, not beside the backups.
  - You're alerted if no backup arrives. GitHub can pause scheduled jobs in quiet repos, so failure may be silent. **Owner chose GitHub's failure emails only (2026-12-16)**: a failed run emails you, but a paused schedule doesn't, so check the bucket's newest file now and then.
  - **Done when:** you've restored a backup to your PC and signed in to it.

- [x] **1.10 Errors and uptime (S).** Add an error tracker with personal data and page content removed, and an outside uptime check **every few hours**, not minutes, so it doesn't keep the app awake.
  - **Uptime: a GitHub Actions workflow (`uptime.yml`) every 6 hours** (owner, 2026-12-16). A failure emails the owner; GitHub can pause it silently after 60 quiet days. It also records the wake-up time for exit gate 1. UptimeRobot's free plan checks every 5 minutes, which would keep the app awake.
  - **Error tracker: not yet** (owner, 2026-12-16). Errors are only in Azure's live log stream for now. Revisit before any reader is invited; Sentry's free Developer plan was the suggestion, with request data, local variables and breadcrumbs stripped.
  - **Done when:** a manual run of the uptime check passes on GitHub, and a forced failure emails you.

### Exit gate 1
- [x] Two accounts (Google and Microsoft) can sign in on the live site
- [x] No login token is visible in the browser's storage
- [x] A backup has been restored
- [x] A first visit after sleeping takes a time you can accept. If not, decide about Oracle now. **Accepted (owner, 2026-12-16):** 22 to 30 seconds measured; consider paying for an always-on app if it reaches real production use.

---

## Phase 2: Private reading

**Goal:** invited readers can read your work, and nobody else can. You load content with the Django admin for now.

- [x] **2.1 Content models (M).** Series, manuscripts, drafts, chapters and revisions, from the [data model](#reference-data-model).
  - Series names are unique **per author**, so two authors can use the same name.
  - A book's series is optional, and empty means standalone (D7). No series name is special.
  - New chapters are hidden and new drafts are private.
  - **Done when:** the database itself rejects duplicates, not just the forms.

- [x] **2.2 Seed data (S).** A command creates an admin, two authors, three readers, and books covering every case: hidden, upcoming, public, force-hidden, standalone, series-level access, and a series that happens to be named "Standalone".

- [x] **2.3 The access module (L).** This is the most important code in the project.
  - One module answers "what may this user do with this thing?" and "which things can this user see?". Every page, API and download uses it.
  - It follows the [access rules](#reference-access-rules) exactly.
  - A standalone book gets nothing from the series level (D7). **Find series grants by starting from the book** (`series__manuscripts=book`), which matches nothing for a standalone one. Never `filter(series=book.series)`: when that's empty it matches every book-level and draft-level grant, and every author's standalone books. A test proves that someone with a grant on one standalone book can't open another.
  - Pages fetch content only through it: `Chapter.objects.visible_to(user)`, never `Chapter.objects.get(...)`.
  - **Done when:** one test covers every cell of the access table, at all three grant levels.

- [ ] **2.4 Invites (M).**
  - Links for a series, book or draft, with an expiry and a maximum number of uses.
  - Store only a hash of the token, and show the link once.
  - Opening a link shows what it's for, then asks the person to accept with a button.
  - Redeeming is one database transaction, so a single-use link can't be used twice at once.
  - Tell people here that their reading is recorded and pages are marked.
  - **Done when:** tests cover redeemed, expired, revoked, used up, repeated and simultaneous use.

- [ ] **2.5 The reader (M).**
  - Library, chapter list and reading page as Django templates. Bring over what worked: the clean layout, dark and sepia themes, footnote popups and saved position.
  - Convert markdown on the server, then clean it with `nh3` using a short list of allowed tags.
  - The library groups books by series ID, never by name. A standalone book shows no series line (D7).
  - Next and previous skip chapters this reader can't open.
  - Save progress on the server, so it follows readers across devices.
  - Pages with manuscript text are sent with `Cache-Control: private, no-store`.
  - **Done when:** a script placed in a chapter does nothing, and reading works well on a phone.

- [ ] **2.6 Access history (M).** See [manuscript protection](#reference-manuscript-protection).
  - Record every time chapter text is sent, **before** sending it. If the record can't be saved, the chapter isn't sent.
  - "Finished" is recorded separately, when the reader reaches the end.
  - **Done when:** a test shows that no route returns manuscript text without creating a record.

- [ ] **2.7 Visible mark (S).** The reader's username and a short code, faint and repeated behind the text. It's hidden from screen readers.
  - **Done when:** it's readable in a screenshot of any part of the page and doesn't distract in either theme.

- [ ] **2.8 Safe Django admin (M).** It replaces the old custom panel, so there's no separate panel to build.
  - Serve it from a non-default address, for admins only, with a second step such as an authenticator app (`django-otp`).
  - Manuscript text, comment text and emails aren't shown.
  - Suspend users and force-hide drafts from here. Both go in the audit log, which nobody can edit.
  - Until 3.1 exists, add your chapters through a form or command that never displays existing text.
  - **Done when:** an ordinary user gets a 404 there, and suspending someone takes effect on their next click.

### Exit gate 2
- [ ] Every access-table test passes
- [ ] Someone else's account, given your exact chapter address, gets a 404
- [ ] A real reader redeemed an invite and read a chapter on their phone
- [ ] Removing their access locked them out immediately

---

## Phase 3: The Author Studio

**Goal:** you can manage your own books without the Django admin. This is where React comes in.

- [ ] **3.1 React inside Django (M).**
  - Set up Vite and TypeScript. Django serves the built files.
  - React calls `/api` with the same session cookie and Django's CSRF protection. There's no second login system.
  - API types are generated from the Django API, so a mismatch fails the build. The old signup broke because the two sides disagreed about one field.
  - Never use `dangerouslySetInnerHTML`. Add a lint rule for it.
  - **Done when:** a Studio page lists your books from the API.

- [ ] **3.2 Create and organize (M).** Create, rename and arrange series, books and drafts. Delete asks for typed confirmation and can be undone for 30 days.
  - A new book asks "Part of a series?", off by default. Nothing about a series is asked or filled in unless it's turned on (D7).
  - An existing book has **Convert to Series** or **Convert to Standalone**. A standalone book shows no series field and no series sharing.
  - Convert to Series asks for a name: one of the author's series, or a new one. Creating and moving happen in one transaction.
  - Before converting or moving, say who will gain or lose access, because the book follows its series' grants and open invites. Joining a shared series shows the book to that series' readers at once.

- [ ] **3.3 Upload chapters (L).**
  - Markdown and text files, several at once, or a ZIP. Edit titles and order before saving.
  - The server unpacks ZIPs with limits on size, file count and expanded size.
  - An upload fully succeeds or changes nothing.
  - A file matching an existing chapter asks: replace (as a new revision, in the same position) or add as new?
  - Two files with the same name in different folders are both shown, not silently dropped.
  - **Done when:** you've uploaded a whole real manuscript.

- [ ] **3.4 Arrange and publish (M).** Drag to reorder, with a keyboard alternative. Set chapters to hidden, upcoming or published, one at a time or all together. "Preview as reader" shows exactly what they'd see.

- [ ] **3.5 Readers panel (M).** For each series, book and draft: who has access, at what level, since when and when they last read. Create and revoke invites, and remove readers. If someone also has access at another level, say so. Standalone books have no series-level controls (D7).

- [ ] **3.6 Access history for authors (S).** A filterable list of who opened what and when, for your own books.

### Exit gate 3
- [ ] Your own manuscript was uploaded, arranged and published entirely in the Studio
- [ ] Tests show one author can't see or change another's work through any API route

---

## Phase 4: Feedback and revision

**Goal:** complete the loop. Passing this gate is **launch level A**.

- [ ] **4.1 Leave a comment (M).** Highlight a passage, pick a category and write a note. Comments without a highlight are allowed. The server enforces the draft's comment setting.
  - Save the quote, some text on either side, and the chapter revision.

- [ ] **4.2 Feedback in context (L).**
  - Show the chapter title and surrounding passage, with a link that jumps to it.
  - Group by chapter. Filter by category, reader and status: new, flagged, accepted or dismissed.
  - After a revision, find the passage by its quote and nearby text. If it's gone, say so and show the version the reader saw.
  - **Done when:** comments still make sense after you replace a chapter.

- [ ] **4.3 A reader's own comments (S).** See them with their status, and edit or delete them while new.

- [ ] **4.4 New drafts (M).** Start an empty draft, or copy an earlier one. Copying brings the chapters as hidden, but not comments or draft-level access.

- [ ] **4.5 Where readers stop (S).** Readers who opened and finished each chapter, as a simple table.
  - With server-side binding, grouping by an expression that contains a value can fail (Django #34255). Group by plain columns, and test against Postgres.

- [ ] **4.6 Profile (S).** Username, reading history and comments. Every number comes from one tested query.

- [ ] **4.7 Browser tests (M).** Two journeys in Playwright, run on every pull request. They use a test-only sign-in that can't exist in production:
  1. Invite → sign in → username → read → comment
  2. Upload → publish → see the comment → start a second draft

- [ ] **4.8 Delete the old services (S).** Once the new site has run for a month, delete the old API, Cosmos DB, old Postgres, Static Web App and Auth0 application. **This can't be undone**, and there are no backups (0.3 was dropped), so first make sure nothing in them is still wanted.

### Exit gate 4 = Launch level A
- [ ] Two or more real readers have read and commented
- [ ] You've revised a chapter and shared a second draft
- [ ] A month of use has stayed within the free limits, or you've decided D5
- [ ] No known bug exposes or loses writing

---

## Phase 5: Ready for invited authors

**Goal:** other people can trust it with their unpublished work, without needing your help.

### Trust

- [ ] **5.1 Admin access to private work (S).** Opening it requires a reason (D6). The author sees who looked, when and why.

- [ ] **5.2 Hidden code and tracing (L).** See [manuscript protection](#reference-manuscript-protection).
  - Start with a small experiment: which characters survive copying from Chrome, Safari and Firefox into Word, Google Docs, Gmail and Discord, without upsetting screen readers or search?
  - Build the marker, then an admin tool that finds codes in pasted text.
  - **Done when:** a paragraph copied from the site into Word is traced to the right account, and comments still save clean text.

- [ ] **5.3 Bulk-reading alerts (S).** Slow down and flag accounts that open chapters far faster than anyone reads. Tell the author.

- [ ] **5.4 Request limits (M).** Limit sign-ins, invites, comments, uploads and username checks.

- [ ] **5.5 A second pair of eyes (M).** Have someone else try to reach one author's work from another's account.

### Authors

- [ ] **5.6 Import Word files (M).** Convert `.docx` to markdown with a preview, offering to split at chapter headings. Treat every file as hostile: limit its size and ignore macros and links to outside content.

- [ ] **5.7 Word downloads (M).** Requires 5.2.
  - Off by default, per draft. The server enforces and logs every download.
  - Readers' copies carry a visible mark and the hidden code. The byline is the author's pen name.
  - Authors can always export their own work, unmarked.

- [ ] **5.8 Connected logins (M).** Settings → "Add Microsoft" → sign in there → linked.
  - Both sign-ins happen in the same session, and it asks you to confirm.
  - If that login already has its own account with content, stop and explain. We merge those by hand.
  - Never link automatically because emails match. You can't remove your last login.

- [ ] **5.9 Approve authors (S).** You make someone an author with one action. No public application form yet.

- [ ] **5.10 Email notifications (M).** A daily digest of new comments, and notices of new chapters. Off until someone turns them on.
  - This is the first feature that needs stored emails. Encrypt them, and delete them when notifications are turned off.
  - Emails never contain manuscript text.
  - A scheduled job sends them, because the app may be asleep. It can retry without sending twice.
  - Set up SPF, DKIM and DMARC for your domain.

- [ ] **5.11 Getting started guide (S).** One page for authors and one for readers, plus a contact address.

- [ ] **5.12 Sign in by email code (S).** For people who don't want to use Google or Microsoft. Auth0 sends and checks the code.
  - It uses the email-sending service from 5.10, because Auth0's built-in one is only for testing.
  - Auth0 has to hold these people's email addresses. Our database still doesn't. Say so in the privacy policy (6.1).
  - Limit how often codes can be requested.
  - **Done when:** someone with only an email address can accept an invite and read.

### Exit gate 5 = Launch level B
- [ ] An author other than you completed upload → invite → feedback → second draft without help
- [ ] A test leak was traced
- [ ] The outside check found no way into another author's work
- [ ] Encryption keys have been changed once, as practice

---

## Phase 6: Ready for the public

**Goal:** safe, legal and supportable for people you've never met.

### Legal and privacy

Have these reviewed by someone qualified. This list isn't legal advice.

- [ ] **6.1 Terms and privacy policy (M).** Authors keep all rights to their work. Explain what's recorded, why, for how long, and who can see it.
- [ ] **6.2 Export and delete an account (M).** Decide what happens to a deleted reader's comments and access history, and to a deleted author's books.
- [ ] **6.3 Reports and takedowns (S).** A "Report" link on public drafts and a process for copyright complaints.

### Operations

- [ ] **6.4 Review hosting and cost (M).** Public use will probably outgrow the free limits. Choose: pay Azure to stay awake, or move to Oracle. Upgrade the database for longer recovery history.
- [ ] **6.5 Staging (M).** A separate copy for testing releases, never connected to real data.
- [ ] **6.6 Production sign-in (S).** Review Auth0's production checklist, plan and support. Decide whether to stay or move to Entra External ID **before** many people sign up.
- [ ] **6.7 Recovery drill (S).** Rebuild the whole service from the repo and a backup. Write down how long it took.
- [ ] **6.8 Incident plan (S).** Who does what if manuscripts or accounts are exposed, including how authors are told.

### Product

- [ ] **6.9 Author applications (M).** A public form with a bot check, and a review page. Emails are encrypted, and every submission is treated as hostile text.
- [ ] **6.10 Accessibility (M).** Keyboard use, labels, focus, contrast, and a screen-reader check of reading and commenting.
- [ ] **6.11 Load test (S).** Ten times the traffic you expect, on staging.
- [ ] **6.12 Landing page (S).** Who it's for, how it protects their work (without calling it leak-proof), and a sample chapter anyone can read.
- [ ] **6.13 Professional security test (M).** Fix everything serious before opening.

- [ ] **6.14 Facebook and Apple sign-in (S).** Optional; opening to the public doesn't depend on it.
  - Facebook: complete Meta's go-live checklist, which needs the privacy policy (6.1) and a way to request deletion (6.2).
  - Apple: only once the yearly developer fee is worth paying.
  - **Done when:** each one you turn on works for a new account and as a connected login (5.8).

### Exit gate 6 = Launch level C
- [ ] Everything above except 6.14 is done, with no open serious security issue
- [ ] Level B ran for 30 days with no exposed or lost work
- [ ] A restore was done in the last 30 days
- [ ] Someone answers support messages within a time you've promised

---

## Reference: data model

Every table has a UUID primary key and a created date unless noted.

| Model | Important fields | Rules |
|---|---|---|
| **User** | `username`, `is_author`, `is_staff`, `suspended_at` | No email or password. Username is unique ignoring capitals. |
| **Identity** | `user`, `issuer`, `subject`, `last_used` | Unique on (`issuer`, `subject`). This is the only place an Auth0 ID is stored. |
| **ContactEmail** (Phase 5) | `user`, `email_encrypted` | Exists only while notifications are on |
| **Series** | `owner`, `name` | Unique on (`owner`, name ignoring capitals). No spaces at either end. No name is special. |
| **Manuscript** | `series`, `owner`, `title`, `pen_name`, `deleted_at` | `series` is optional: empty means standalone (D7). Otherwise, same owner as its series. |
| **Draft** | `manuscript`, `name`, `is_public`, `comments_enabled`, `downloads_enabled`, `visible_mark`, `force_hidden_at` | Private, comments on, downloads off, mark on |
| **Chapter** | `draft`, `title`, `position`, `status`, `current_revision` | Status is hidden, upcoming or published. Unique on (`draft`, `position`), checked at the end of the transaction so reordering works. |
| **ChapterRevision** | `chapter`, `number`, `markdown`, `word_count`, `created_by` | Never edited (the database refuses); a change makes a new one. At most 1,000,000 characters. |
| **Grant** | `user`, exactly one of `series`/`manuscript`/`draft`, `role`, `granted_by`, `revoked_at` | One active grant per user per thing. The database enforces "exactly one". |
| **Invite** | `token_hash`, target as in Grant, `expires_at`, `max_uses`, `uses`, `revoked_at` | Gives reader access only. |
| **Comment** | `revision`, `reader`, `category`, `note`, `quote`, `before`, `after`, `status` | Quote is stored without hidden characters |
| **Progress** | `user`, `draft`, `chapter`, `percent` | One per user per draft |
| **AccessEvent** | `user`, `revision`, `kind`, `at`, `mark_code` | Kind is sent, finished or downloaded. Can't be edited. Removed after D2. |
| **MarkCode** | `user`, `draft`, `code` | Random, unique, and meaningless outside the database |
| **AuditEntry** | `actor`, `action`, `target`, `reason`, `at` | Can't be edited |

Deleted books are hidden at once and erased after 30 days. Copies remain in backups until those expire, and the privacy policy must say so.

## Reference: access rules

**Finding someone's role:** collect their active grants on the draft, its manuscript and its series. The highest wins: owner > author > reader. Draft grants can only be reader. A standalone book has no series, so only the first two count (D7). A public draft gives every signed-in user reader access to that draft (D3).

| Action | Reader | Author | Owner | Admin |
|---|:-:|:-:|:-:|:-:|
| Read published chapters | ✓ | ✓ | ✓ | With a reason |
| See titles of upcoming chapters | ✓ | ✓ | ✓ | ✓ |
| Read hidden or upcoming chapters | – | ✓ | ✓ | With a reason |
| Comment, if comments are on | ✓ | ✓ | ✓ | – |
| Download a marked copy | If the owner allows | – | – | – |
| Export an unmarked copy | – | ✓ | ✓ | – |
| Read and sort feedback | – | ✓ | ✓ | – |
| Upload, revise and reorder chapters | – | ✓ | ✓ | – |
| Publish, change status, delete chapters | – | – | ✓ | – |
| Change draft settings | – | – | ✓ | – |
| Invite and remove readers | – | – | ✓ | – |
| See access history | – | – | ✓ | With a reason |
| Rename or delete books and drafts, convert or move books between series | – | – | ✓ | – |
| Suspend users, force-hide drafts | – | – | – | ✓ |

"Author" here means a co-author given access to someone's book. "Admin" applies to *other people's* books; on your own, you're the owner. Until 5.1 is built, admins can't open other people's private work at all.

**These override the table**
1. **Suspended:** no access to anything except a page explaining why.
2. **Force-hidden draft:** only its owner can open it, with a notice. Admins need a reason.
3. **Deleted:** nobody can open it. The owner can restore it for 30 days.
4. **No access:** answer 404, never 403, so nobody can discover private work by guessing.
5. **Not signed in:** no manuscript text, except the landing-page sample.

## Reference: manuscript protection

| Layer | What it does | Arrives |
|---|---|---|
| Access checked on every request | Removal takes effect on the next click | 2.3 |
| Access history | Who was sent what, and when | 2.6 |
| Visible mark | Discourages screenshots and may identify them | 2.7 |
| Hidden code | May identify copied text | 5.2 |
| Bulk-reading alerts | Catches someone harvesting a book | 5.3 |
| Download control and marked copies | No unapproved downloads; copies may be traceable | 5.7 |

### Access history
- **Sent** means the server delivered the text. **Finished** comes from the browser and can be faked or missed. Investigations rely on "sent".
- Store the user, revision, time and mark code. Don't store IP addresses unless an investigation needs them and the privacy policy allows it.

### The hidden code
- Each reader has a different random code **per draft**. It never contains a name, email or ID.
- Characters go only **next to spaces**, never inside words.
- It includes a checksum, so damaged or chance matches are rejected.
- It's repeated in every paragraph long enough to hold it. Very short paragraphs may carry none.
- It's added on the server after the markdown is cleaned. Readers never receive an unmarked copy once 5.2 is live.
- The Studio always uses the clean original, so marks can't get into a manuscript. Remove these characters from all uploads and comments.

### Limits to remember
- **Copied text:** the hidden code can be stripped deliberately or removed by some apps.
- **Screenshots:** the visible mark can be cropped or edited out.
- **Retyped text:** neither survives.
- **A match isn't proof.** The account could be shared or stolen, or a code planted. Treat it as a lead, and talk to the person before acting.
- **Don't block copying or right-click.** It's easily bypassed, and it interferes with comments and accessibility.

## Reference: security rules

**Sign-in and sessions**
- No passwords, in our database or in our Auth0 account.
- No login tokens in the browser. The session cookie is `Secure`, `HttpOnly` and `SameSite=Lax`.
- Sessions are stored in the database, so they can be ended at once.
- Admins need a second step.

**Pages and scripts**
- Content Security Policy: scripts only from our own site, no inline scripts, and no framing by other sites.
- No scripts or fonts from outside CDNs.
- Never mark user text as safe. Markdown is the one exception, and it goes through `nh3` in one function.

**Data**
- Encrypt emails with a key kept outside the database. Support two keys at once so they can be changed.
- Never log emails, tokens, invite links, comment text or manuscript text. Postgres errors quote the refused row, so log errors only through the formatter in `config/logs.py`.
- Values travel separately from the SQL (`server_side_binding`, in every environment), because hosts and Postgres keep SQL text. Never build SQL with manuscript text, or any user's text, inside it. When changing database host, check that its logs don't quote failed rows.
- Error pages show a reference number, never technical details.

**Requests**
- Anything that changes data is a POST with CSRF protection. Opening a link never changes anything.
- Every ID in a request is checked, including IDs inside lists.
- Limit the size of every upload, field and list.

**Infrastructure**
- The app's database user can't change the database structure; only the migration step can.
- Secrets live in Azure, never in the repo or the image.
- Dependency updates are checked weekly. Security fixes go out within days.

## Reference: lessons from the old app

Each was a real fault in the Flask version. Each becomes a permanent test in the task shown.

| What went wrong | What the new app must prove | Task |
|---|---|---|
| Nobody could choose a username, because the page expected a field the API didn't send | A new person can sign up, start to finish | 1.4, 4.7 |
| Suspended users could keep reading | Suspension works on the next request | 1.5 |
| Only one author could have a "Standalone" series | Two authors can each have standalone books, or use the same series name | 2.1 |
| Public drafts were listed but wouldn't open | Anything listed can be opened | 2.3 |
| Series-level access didn't open books | Access works at all three levels | 2.3 |
| Force-hidden drafts could still be read | Readers are blocked at once | 2.3 |
| Hidden chapters could be read by ID | Status is checked when opening | 2.3 |
| Invites crashed on a timezone comparison | Invites redeem, and expiry works | 2.4 |
| HTML in chapters and applications could run scripts | Submitted HTML never runs, on any page | 2.5, 6.9 |
| "Next" vanished before a hidden chapter | Next skips to the one you can open | 2.5 |
| Failed history records were silently skipped | No record means no chapter | 2.6 |
| Any signed-in user could create projects | Only authors can | 3.2 |
| Edited chapter titles were lost on upload | Titles save as edited | 3.3 |
| Re-uploading moved a chapter to the end | Position is kept | 3.3 |
| New uploads were visible to readers immediately | New chapters start hidden | 3.3 |
| One author could reorder another's chapters | Every ID in a list is checked | 3.4 |
| Draft invites couldn't be listed | The readers panel works at all levels | 3.5 |
| Comments were accepted when turned off | The server enforces it | 4.1 |
| Reading counts were multiplied | Counts match hand-counted examples | 4.5, 4.6 |
| Word files named the downloader as the author | The byline is the pen name | 5.7 |
| Account linking could be triggered by opening a link | Linking needs both sign-ins and a confirmation | 5.8 |

## Reference: settings and secrets

| Setting | Secret? | Purpose |
|---|:-:|---|
| `DJANGO_SETTINGS_MODULE` | No | Chooses production settings |
| `SECRET_KEY` | **Yes** | Signs sessions. Changing it signs everyone out. |
| `DATABASE_URL` | **Yes** | The app's limited database user, over TLS |
| `MIGRATION_DATABASE_URL` | **Yes** | Used only by the migration step |
| `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS` | No | Your domain |
| `OIDC_ISSUER`, `OIDC_CLIENT_ID` | No | Auth0 address and application. Named neutrally so the provider can change. |
| `OIDC_CLIENT_SECRET` | **Yes** | Lets Django complete sign-in |
| `FIELD_ENCRYPTION_KEYS` | **Yes** | Newest first (Phase 5). **Losing them loses the emails.** |
| `ADMIN_PATH` | No | Address of the Django admin. It isn't a security control. |
| `EMAIL_API_KEY`, `EMAIL_FROM` | **Yes** / No | Notifications (Phase 5) |
| `ERROR_TRACKER_DSN` | No | Error reports |

Use Container Apps secrets to begin with. Moving them to Azure Key Vault with a managed identity is good practice for work; check its cost first. Keep an offline copy of the encryption and backup keys.

## Reference: staying free

Limits checked on 2026-12-11. They change, so check again before 1.8 and every few months.

| Service | Free allowance | What it means for us |
|---|---|---|
| Azure Container Apps | 180,000 vCPU-seconds, 360,000 GiB-seconds and 2 million requests a month | About **200 hours awake** at ¼ CPU and 0.5 GB, or 6.5 hours a day |
| Neon | 1 GB, 100 compute hours and 5 GB of traffic per project a month | Roughly 400 hours at the smallest size. Thousands of chapters fit. Over the limit, the database stops until the next month instead of charging. |
| Auth0 | 25,000 monthly users | Plenty. Check which features are included. |

Sources: [Container Apps pricing](https://azure.microsoft.com/en-us/pricing/details/container-apps/), [Neon plans](https://neon.com/docs/introduction/plans), [Auth0 pricing](https://auth0.com/pricing)

**What uses up the hours**
- Each visit keeps the app awake for about 5 minutes afterwards (the idle timer, D5). A longer timer would use the allowance faster.
- Uptime checks and bots wake it. Check every few hours at most, and keep `robots.txt` restrictive.
- Scheduled jobs in Container Apps count towards the same allowance.

**Going over means paying, not stopping.** Staying awake all month would use about 3.6 times the free amount. Look at usage weekly for the first two months.

**Move to Oracle, or pay, when** the app is regularly awake more than about 6 hours a day, or the slow first visit bothers readers.

## Runbooks

### Deploy
1. The pull request has passed its tests.
2. If the database changes, the change works with both the old and new code: add first, remove in a later release.
3. For a risky change, run a backup by hand first.
4. Merge. GitHub builds, migrates, then starts the new version.
5. Check sign-in, the library, one chapter and the Studio.

### Roll back
1. Start the previous container version.
2. Leave the database alone. Step 2 above is what makes this safe.

### Restore the database
1. Stop the app, so nothing new is written.
2. Less than a few hours ago? Use Neon's own restore. Otherwise create a new database and load the latest backup into it. `scripts/restore_backup.py` loads one locally; see `docs/BACKUP_SETUP.md`.
3. Point the app at it, check the newest comments and chapters, then start the app.
4. **Reapply removals and suspensions made since the backup.** Otherwise people you removed regain access.
5. Write down what was lost, and tell anyone affected.

### Suspected leak
1. Save the evidence: address, screenshots, date and text.
2. Put the text through the tracing tool, and look for a visible mark.
3. Compare with the access history for that draft.
4. Remove the account's access while you look into it, and tell the author.
5. Contact the person. Remember that a match isn't proof.

### Exposed secret
1. Replace it at the source, then in Azure, then restart.
2. If it was `SECRET_KEY`, everyone is signed out, which is what you want.
3. Check the logs for use of the old one. Deleting it from Git isn't enough.

### Move from Azure to Oracle
1. Set up the server: automatic security updates, a firewall allowing only web traffic, and SSH by key only.
2. Run the same container behind a web server that handles certificates.
3. Copy the settings, and add the new address in Auth0 if it changes.
4. Test, then change the DNS record. The database doesn't move.

## Scaling: what to change, and when

| Trigger | Change |
|---|---|
| Awake more than 6 hours a day | Pay for one always-on replica, or move to Oracle |
| More than one replica is needed | Shared storage for request limits, and a check on total database connections |
| Library pages are slow | Look for repeated queries first, then add indexes |
| Access history reaches millions of rows | Split the table by month |
| Emails or imports are slow | A dedicated background worker |
| Readers need search | Postgres full-text search, limited by the access module |
| Auth0 limits or price become a problem | Move to Entra External ID. Only `Identity` and the sign-in code change, but users must reconnect. |

## Not doing yet

- Payments and subscriptions
- Public discovery, ratings or followers
- Mobile apps
- Writing or editing chapters in the app
- Real-time collaboration
- AI features
- Custom admin dashboards, a health page or in-app support messages
- Wording changes as a watermark, unless an author asks

---

## Change log

| Date | Change |
|---|---|
| 2026-12-10 | Version 1: repair the Flask app |
| 2026-12-10 | Version 2: rebuild in Django and React on Azure Container Apps, with manuscript protection |
| 2026-12-10 | Finalized: sign-in methods and admin access confirmed, remaining defaults adopted, Phase 0 updated because the old site is down |
| 2026-12-10 | Added progress tracking in `STATUS.md` and `CLAUDE.md` |
| 2026-12-10 | 0.5 changed to making the old repo private |
| 2026-12-10 | The rebuild moves to a new public repo (0.7), and the Flask version is published as a snapshot (0.6) |
| 2026-12-10 | Planning files copied into this repo, with details about the old repo removed. Tracking continues here. |
| 2026-12-10 | 0.3 dropped: no backups of the old databases, because the data is easy to re-enter. 4.8 updated to match. Exit gate 0 passed. |
| 2026-12-11 | 1.8 gains a step to lengthen HSTS, because 1.6 starts it at an hour |
| 2026-12-11 | 1.8 split into 1.8a to 1.8e, after rereading Azure's and Neon's docs. Adds stricter database TLS. |
| 2026-12-11 | Hosting region set to central US (1.8b) |
| 2026-12-11 | Hosting region moved to west US: Neon Oregon, Azure West US 2 (1.8b). Closer to the owner. |
| 2026-12-11 | Container registry chosen: public ghcr.io, published on each merge to `main`. Moved from 1.8d to 1.8c, because Azure needs the image first. |
| 2026-12-13 | Idle timer moved from 1.8c to 1.8d: the portal can't set it, and the deploy can. 1.8c ticked. |
| 2026-12-13 | 1.8d: migrations run as a Container Apps job in Azure, not on GitHub's machine; GitHub's Azure identity gets a custom role that can't read secrets. |
| 2026-12-14 | D5 changed: keep the default 5-minute idle timer instead of 30 minutes, during development. Removed from 1.8d's work. |
| 2026-12-14 | 1.8d ticked. The deploy passes the migration job its full settings on each run (noted under 1.8d). |
| 2026-12-14 | 1.8e: use an Auth0 custom domain; the site is `bespoke.nicholasnevins.org`, DNS at Cloudflare. |
| 2026-12-14 | The domain has expired, so 1.8e split: 1.8e is production sign-in on the Azure address; new 1.8f is the address and Auth0 custom domain, due before any reader is invited. |
| 2026-12-15 | 1.4 and 1.8e ticked: Google and Microsoft sign-in work on the live site through the production Auth0 application. Exit gate 1's first item ticked. |
| 2026-12-16 | D4: backups go to Cloudflare R2. 1.9: alerts are GitHub's failure emails only, accepting that a paused schedule is silent. |
| 2026-12-16 | 1.9 ticked: a nightly backup made by the workflow was restored locally and signed in to. Exit gate 1's "A backup has been restored" ticked. The backup key is post-quantum, so the workflow builds age v1.3.1. |
| 2026-12-16 | 1.10: uptime is a 6-hourly GitHub Actions check; the error tracker is deferred until before readers are invited (owner). |
| 2026-12-16 | 1.10 ticked: the uptime check passed on GitHub, and a forced failure emailed the owner. The error tracker stays deferred. |
| 2026-12-16 | Exit gate 1 passed. Signed in on the live site, scripts see only the CSRF cookie and browser storage is empty; the session cookie is HttpOnly and holds only an ID. The owner accepts a 22 to 30 second first visit for now. Phase 2 begins; 1.8f stays open until before readers are invited. |
| 2026-12-16 | 1.8f: the owner bought `nicholasnevins.com`. The site moves to `bespoke.nicholasnevins.com`, sign-in to `login.bespoke.nicholasnevins.com` (DNS at Cloudflare). HSTS: this site only, a year, no preload. |
| 2026-12-16 | 1.8f and 1.8 ticked: signed in at `bespoke.nicholasnevins.com` with Google and Microsoft through `login.bespoke.nicholasnevins.com` (logins stored under the new issuer), and the live site sends a one-year HSTS header. The certificate's renewal is checked before 2027-06-16. |
| 2026-12-17 | 2.1 ticked: tests show Postgres itself refusing duplicates. Added while building it: series names can't start or end with spaces, a revision holds at most 1,000,000 characters, and the live logs leave out the rows that database errors quote. People with writing can't be deleted until 6.2 decides how. |
| 2026-12-17 | D7 (owner, after two earlier versions that day): a book's series is optional and nothing depends on a series name, so "Standalone" is an ordinary name. One book table, chosen over separate stores for standalone and series books. 2.1, 2.2, 2.3, 2.5, 3.2 and the data model updated. |
| 2026-12-17 | Server-side binding turned on in every environment (owner), so manuscript text isn't in the SQL that hosts and Postgres keep. Neon's settings, read that day, already left failed statements and row details out of its error log; a default Postgres logs both. |
