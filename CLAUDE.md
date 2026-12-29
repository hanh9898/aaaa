# forge-bot

Bots that review code, triage issues and fix bugs. Python 3.11+, built on Pydantic AI and packaged as Pax plugins.

The owner speaks Vietnamese: talk to them in Vietnamese, in short plain sentences. Code, docs and commits are in English.

## Layout (target, nothing is built yet)

- `core/`: small library. Gate, journal, idempotency keys, one run per job. Knows nothing about review, bugs or any forge.
- `plugins/`: `review`, `triage`, `fix`. Each exposes one tool whose pipeline runs in code.
- `connectors/`: `memory` (for tests) and one real forge. All implement the `Forge` protocol.
- `reference/rv/`: earlier prototype. Read it for ideas and reusable git code. Do not import it or edit it.

Dependency direction: plugins import core, never each other and never a connector. The entry point wires a connector in.

## How to work

1. Read `docs/status.md` for the current step and open questions.
2. Read only that step's file in `tasks/`. It names the other files it needs.
3. Finish its "Done when" checks. Then update `docs/status.md` with results and anything the next session must know.
4. Stop and report. Do not start the next step without the owner's approval.

Load on demand, not up front:

- `docs/design-principles.md`: before a design choice or a review. Cite IDs such as DP-3.
- `docs/project-goals.md`: before measuring or claiming that something works.
- `docs/findings.md`: before looking anything up about Pax, the Harness or other review tools.
- `/litmus`: when unsure whether an idea is worth building.

## Hard rules

- Never post to a real repository, push, or call a paid model without the owner's go-ahead for that run.
- Never report a number that was not measured. Write `UNMEASURED`.
- A new workflow must not need a change in `core/`. If it does, stop and explain why.
