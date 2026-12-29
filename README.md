# forge-bot

A minimal, extensible agent for repository work, where code enforces the order: work, verify, then act.

Early development. So far: the core, the `review` workflow, and an in-memory forge that posts nothing.

```
uv sync
uv run pytest
uv run forge-bot review --repo PATH --base main --model PROVIDER:NAME
```

The last command calls the model you name, which may cost money. It prints JSON and exits 0, or 2 when the result
is unknown. An unknown result never means "no problems".

In Pax, install `forge_bot.review.plugin:ReviewPlugin` to get the `review_changes` tool.

See `docs/PLAN.md` for the principles and architecture.
