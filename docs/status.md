# Status

**Current milestone:** M1 done on 2026-12-29, waiting for the owner. M2 not started.

## Results

- `core`, `review` (find, scope to the diff, verify in a fresh context, comment), `memory` forge, runner, Pax plugin.
- `uv run pytest`: 23 passed on Python 3.11, 3.12 and 3.13, scripted model, real temporary git repositories.
- Both hosts run `review`: the runner, and `pax -p` with the plugin as a drop-in file.
- Each principle was broken on purpose once, and at least one test failed each time (P1 to P7).
- Real-model quality, cost and time: UNMEASURED. Never run against a real model or forge.
- Earlier, M0: H1 true (a plugin loads without Pax), H2 false (Harness is not a journal or a whole budget).

## Decisions

- The core uses only the standard library, with its own journal and attempt and time budgets.
- The token ceiling is Harness `SpendLimits` in the workflow, with its counters kept in the journal.
- Extensions are installed packages, found by entry point.

## Known limits

- An effect interrupted while posting is never retried; the run reports `unknown`.
- The journal is one local file. Separate CI machines do not share it (H4, M3).
- A comment's key is the path and the line's text, so a bug fixed and reintroduced on the same text is not reposted.
- Step results are cached per base and head, so changing the model needs a new journal (matters for M2).
- Under Pax nothing is posted and there is no token ceiling.
- Start the runner as `forge-bot` or `python -I -m forge_bot.runner`; plain `-m` imports from the working directory.
- No sandbox yet: `review` runs no code from the repository (M6).

## Open questions for the owner

1. M2: which repositories and languages, which model, what spending cap, and approval to run.
2. M3: GitLab or GitHub first, and which version.

## Noted, not done

- `docs/research/` is in Vietnamese, although docs are meant to be in English.
