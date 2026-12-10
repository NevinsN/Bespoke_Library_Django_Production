# Current status

Claude keeps this file up to date. It describes **now**; the plan is in [LAUNCH_ROADMAP.md](LAUNCH_ROADMAP.md).

**Last updated:** 2026-12-10

## Now

- **Phase:** 0, Retire the old app safely
- **Done:** 0.1, 0.2, 0.5, 0.6 and 0.7.
  - 0.6: the Flask snapshot is public; the user reported linking it from their portfolio site.
  - 0.7: this repo is public with a first commit on `main`, checked with no login. The user reported turning on secret scanning and push protection before the push, and that a new session here correctly said where we are.
- **In progress:** nothing.
- **Not started:** 0.3 (back up the old databases) and 0.4 (keep the old site down). Both are done from `../Bespoke_Library`.
- **Branch:** `main`. Start a task branch for 1.1.

## Next step

**Task 0.4: keep the old site down** (recommended before 0.3, because the old site has known security holes). Read roadmap 0.4. The work happens in the old repo, `../Bespoke_Library`, and in Azure, Render, Railway and Oracle, which the user checks.
1. Disable the old repo's Azure Static Web Apps workflow, without pushing to that repo's `main`. Disabling it on GitHub (Actions → the workflow → Disable) needs no push.
2. The user checks Render, Railway and Oracle, and whether the old frontend still loads.

The old repo's tracking now just points here. Track everything in this file.

## Waiting on the user

- [ ] Confirm 0.4 next, or choose 0.3

## Outside the repo

| Thing | State | How we know |
|---|---|---|
| Old repo | Private, no forks | Checked with no login; forks reported by user, 2026-12-10 |
| Flask snapshot repo | Public, one commit | Checked with no login, 2026-12-10 |
| This repo on GitHub | Public; secret scanning and push protection on | Settings reported by user, 2026-12-10 |
| Old API | Down; its Oracle services stopped, reason unknown | User, 2026-12-10 |
| Render and Railway | Unknown; the old repo mentions both | Not checked |
| Old frontend (Azure Static Web Apps) | Unknown; may still load | Not checked |
| Deployment on push to the old repo's `main` | Assumed on | Workflow file exists; GitHub not checked |
| Old Cosmos DB | Not backed up | Not checked beyond its key and host |
| Old Postgres | Location unknown; may have been on the Oracle server | Not checked |
| New Auth0, Neon and Azure setup | Not created | Nothing built yet |

## Known problems

- `gh` (GitHub's command-line tool) wasn't installed when checked, so the user creates repos and changes GitHub settings on github.com.

## Recent sessions

Newest first, 5 at most.

- **2026-12-10 (2):** Published the Flask snapshot and ticked 0.6. Created this repo, copied in the plan with details about the old repo removed, and pushed the first commit.
- **2026-12-10 (1):** Analyzed the old app, chose the Django rebuild, finalized the roadmap and set up tracking. Old repo made private, Flask work saved.
