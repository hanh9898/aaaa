# Step 1: review plugin and the smallest core

**Read:** `docs/design-principles.md`, the "Pax" part of `docs/findings.md`, `reference/rv/rv/core.py` and `plugins.py`.

## First, a 30-minute experiment

Claim: one Python function can serve both a Pax plugin tool and a direct call in CI.

- Build a throwaway plugin with one `review` tool that calls a plain function, using a scripted model.
- **Pass:** the function runs from the Pax tool, and from Python without Pax.
- Also record what `pax -p "/review"` does. It is not required to work.
- **Fail:** the function needs Pax internals to run. Then stop and report.

## Then build

1. `core/`: run a declared list of steps; `Gate` results; `Effect` with a key; append-only journal; a lock per job. Only what review needs. No sandbox, no approvals, no child jobs yet.
2. `plugins/review/`: find, verify in a fresh context, drop findings outside the diff, record. Port the useful parts of `rv`.
3. A Pax plugin that exposes the `review` tool and `/review`, plus a plain entry point for CI.
4. `connectors/memory`: a fake forge that stores comments in a list.

## Done when

- [ ] Tests cover DP-1 to DP-6 and DP-8 to DP-11 with a scripted model and real temporary git repositories.
- [ ] The DP-12 search finds nothing in `core/`.
- [ ] On the evaluation set, G-1 and G-2 are no worse than the baseline.
- [ ] `docs/status.md` states the result of the experiment.

**Out of scope:** any real forge, triage, fix.
