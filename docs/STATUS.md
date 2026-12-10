# Current status

Claude keeps this file up to date. It describes **now**; the plan is in [LAUNCH_ROADMAP.md](LAUNCH_ROADMAP.md).

**Last updated:** 2026-12-10

## Now

- **Phase:** 1, A secure skeleton, live on Azure. Exit gate 0 passed on 2026-12-10.
- **Phase 0 summary:** all tasks closed. 0.3 (database backups) was dropped by the user's decision; see the roadmap's change log. 0.4 was checked from outside (old site and API don't answer) plus the user's dashboard checks. Gate check: the new repo's history has only its own commits, and `legacy-flask` is on the old repo's GitHub.
- **In progress:** nothing.
- **Branch:** `main`. Start task branches from here on, beginning with `1.1-start-project`.

## Next step

**Task 1.1: start the Django project.** Read roadmap 1.1, plus "Main packages" and "Choices that are hard to change later".
- Python 3.12.4 is installed. Django 6.1 needs 3.12 or newer, so that's fine.
- For the lock file, `uv` isn't installed. It's free; suggest it (it manages the virtual environment and writes `uv.lock`), and ask before installing.
- Create the project with separate development, test and production settings. Production settings must stop with a clear message if a required setting is missing.
- **Don't run `migrate` yet.** 1.3 adds the custom user model, which must come before the first migration. `runserver` warns about unapplied migrations; that's expected.
- Add `ruff`. Explain new Django ideas (project vs app, settings modules, `manage.py`) as they come up.
- **Done when:** `python manage.py runserver` shows a page.

## Waiting on the user

- [ ] OK to install `uv` (1.1)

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

- **2026-12-10 (3):** Ticked 0.7 and moved tracking here. Ticked 0.4 (checked from outside, plus the user's dashboard checks). User dropped 0.3. Passed exit gate 0.
- **2026-12-10 (2):** Published the Flask snapshot and ticked 0.6. Created this repo, copied in the plan with details about the old repo removed, and pushed the first commit.
- **2026-12-10 (1):** Analyzed the old app, chose the Django rebuild, finalized the roadmap and set up tracking. Old repo made private, Flask work saved.
