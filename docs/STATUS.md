# Current status

Claude keeps this file up to date. It describes **now**; the plan is in [LAUNCH_ROADMAP.md](LAUNCH_ROADMAP.md).

**Last updated:** 2026-12-10

## Now

- **Phase:** 0, Retire the old app safely
- **Done:** 0.1, 0.2, 0.5 and 0.6 (the Flask snapshot is public, and the user reported linking it from their portfolio site).
- **In progress:** 0.7. The first commit is pushed to `main`. The user reported turning on secret scanning and push protection before the push; Claude couldn't check those settings without a login.
- **Not started:** 0.3 (back up the old databases) and 0.4 (keep the old site down). Both are done from `../Bespoke_Library`.
- **Branch:** `main`. Start a task branch for 1.1.

## Next step

**Finish 0.7.**
- Open a new Claude session in this folder and check it can say where we are. That's 0.7's "Done when". If it can, tick 0.7.
- Then, in `../Bespoke_Library`, replace its `docs/STATUS.md` with a short pointer to this file, and commit that on its `rebuild` branch with the user's OK.

**Then:** 0.3 or 0.4, whichever the user prefers. 0.4 matters more, because the old site has known security holes.

## Waiting on the user

- [ ] Open a new session in this folder to check 0.7
- [ ] Choose 0.3 or 0.4 next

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
