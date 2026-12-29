# Status

**Current milestone:** M0 done on 2026-12-29, waiting for the owner. M1 not started.

## Results

Pass criteria: `experiments/m0/README.md`. Run each probe from the repository root with:

```
PYDANTIC_AI_NO_VERSION_CHECK=1 uv run --no-project --python 3.12 \
  --with pydantic-ai-pax==1.1.0 python -I -B experiments/m0/<probe>.py
```

**H1: true** (`h1.py`). A `Plugin` subclass loads from `module:Class` and its tool runs on a plain `Agent`.
No Pax app, session or settings file is touched, and the repository's `.pax/settings.json` has no effect.

- The probe builds the plugin with no `PluginHost`. A plugin that uses `self.host` will not work this way.
- Without the variable above, criterion 3 fails: `pydantic-ai` itself (no Pax needed) writes
  `~/.cache/pydantic-ai/version-check.json` for its daily update check. The runner must set it.

**H2: false** (journal true, budget false).

- Journal (`h2_journal.py`): `SqliteStepStore` keeps intent and completion per key across a killed process.
  Output: `comment:a` skipped, `comment:b` read as unknown, `comment:c` posted once.
  It is shaped for agent tool calls (`run_id` holds the job, `tool_call_id` the key) and has no atomic claim,
  so two concurrent runs could both act.
- Budget (`h2_budget.py`): `SpendLimits` limits only model spend (`usd`, `tokens`). No attempt or time ceiling.
  Shipped stores are in-memory, Redis and Postgres; with the default, a new process starts from zero.

## Decisions

- Budget: write the smallest version in the core (the fallback in the plan).
- Run the runner with `python -I`, so modules in the repository under study cannot shadow installed ones.
- `experiments/m0/` is deleted in M1.

## Open questions for the owner

1. Journal: write our own small one (recommended), or use `SqliteStepStore` and add
   `pydantic-ai-harness` to the core? Needed before M1.
2. Which repositories and languages, model and spending cap for the evaluation set? Needed for M2.
3. GitLab or GitHub first, and which version? Needed for M3.

## Noted, not done

- `docs/research/` is in Vietnamese, although docs are meant to be in English.
