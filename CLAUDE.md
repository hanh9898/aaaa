# forge-bot

A minimal, extensible agent for repository work: review, triage, fix.

`docs/PLAN.md` is the source of truth: principles, architecture, measures, milestones and when to stop and ask. Read it before working.

## Session start

1. Read `docs/status.md`: current milestone, results, open questions.
2. Read only the current milestone in `docs/PLAN.md`.
3. At the end of a milestone, update `docs/status.md`, report, and wait for the owner's approval.

## Code

- `src/forge_bot/core.py`: steps, gates, effects, journal, budget. Standard library only.
- `src/forge_bot/review/`: the `review` workflow and its Pax plugin. `forge.py`: forges. `runner.py`: CI entry point.
- Test with `uv run pytest`. Tests use a scripted model and temporary git repositories.

## Hard rules

- The owner reads Vietnamese: talk to them in short, plain Vietnamese. Code, docs and commits are in English.
- Never push, post to a real repository, or call a paid model without the owner's go-ahead.
- Never report a number that was not measured. Write `UNMEASURED`.
- A new workflow must not need a change in the core. If it does, stop and explain why.

## Load on demand

- `docs/research/`: why the direction and architecture were chosen.
- `/litmus`: when unsure whether an idea is worth building. The principles and goals it asks for are in `docs/PLAN.md`.
