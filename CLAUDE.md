# Bespoke Library

A private beta-reading platform for novelists, being rebuilt from scratch in Django and React. **This repo is public.**

The old Flask app is kept for reference only: don't repair it, run it or restart it. Two folders next to this one hold it:
- `../Bespoke_Library_Flask`: a public snapshot of the Flask code. Use it to read how the old app worked.
- `../Bespoke_Library`: the old private repo. Use it only for the remaining Phase 0 tasks (0.3 and 0.4).

## Where things are written down

| File | Holds | Authority on |
|---|---|---|
| `docs/LAUNCH_ROADMAP.md` | The plan, decisions, rules and task checkboxes | What to build, and which tasks are done |
| `docs/STATUS.md` (loaded below) | Where we are right now | What's in progress, what's next, what's blocked |
| Git and the code | What actually exists | Everything, if a document disagrees |

@docs/STATUS.md

## Starting a session

If the contents of STATUS aren't already in your context, read `docs/STATUS.md` first. "Continue" isn't permission to commit, push or delete.

1. Compare STATUS with `git status`, the current branch and recent commits. If they disagree, trust git, fix STATUS and tell the user what was out of date.
2. Read the roadmap section for the current task, plus any Reference section it points to. The roadmap is long, so don't read all of it each time.
3. If the user asks to "continue", say in a line or two where we are, then take the "Next step" in STATUS. Anything listed under "Waiting on the user" still needs their answer.

## Keeping track

Update STATUS without being asked:
- when a task starts, finishes or gets blocked
- when the user makes a decision or reports doing something outside the repo, such as in Azure, Auth0, Neon or Oracle
- before ending any turn that changed the project, so a session that stops suddenly loses nothing

How to update it:
- **Replace, don't append.** STATUS describes now. Keep it under about 80 lines, with only the last 5 entries under "Recent sessions".
- **Tick a roadmap box only when its "Done when" has been checked.** Note how it was checked in STATUS. Code that's written but unchecked is "in progress".
- **Separate what was checked from what the user reported** and from what's assumed.
- **Make "Next step" specific** enough for a session with no memory of this one.
- **Changes to the plan go in the roadmap**, with a line in its change log. Don't keep a second copy of decisions in STATUS.
- **Passing an exit gate** means checking every item in it, then updating "Where we are" in the roadmap.
- Commit STATUS and roadmap updates with the work they describe.

## Working rules

- Work on a branch and include the task ID in commits, for example `1.3 Add custom user model`. Commit and push only when the user asks.
- **Everything committed here is public.** Never commit secrets, email addresses, invite links, personal file paths or manuscript text, not even as test data. Use invented text.
- Commits use the GitHub no-reply address set in this repo's local Git config. Check it before the first commit in a new clone; the default Git email on this PC is a personal one.
- Never push a branch from `../Bespoke_Library` to this repo, and never make that repo public. Its history must stay private.
- In the old repo, until task 0.4 is done, pushing to `main` or opening a pull request into it can deploy the old frontend. Never trigger its `migrate.yml`, and don't run its `tests/*.py`, which connect to the real database.
- Never print values from `.env` or `local.settings.json`, in either repo.
- Hosting must stay free for now. Say so before adding anything that could cost money.
- The user is learning Django and already knows some React. Briefly explain new Django ideas as they come up.
