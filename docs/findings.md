# Findings so far

Checked on 2026-12-29 and 2026-12-30 by reading source and documentation, unless a line says otherwise. Nothing here was measured. Recheck a line against the installed version before relying on it.

## Pax and the Pydantic AI Harness

Source: `github.com/pydantic/pydantic-ai`, commit `80fec47`. Harness release on PyPI: 1.1.0.

**Plugins** (`src/pydantic_ai_pax/docs/writing-plugins.md`)
- A plugin subclasses `Plugin`. `get_capabilities()` adds tools and instructions, `get_commands()` adds slash commands, `Plugin[Model]` declares typed settings, `on_turn_start` and similar react to events.
- Pattern to copy: `builtin_plugins/macroscope.py` adds `/review`. Its command only submits a prompt that asks the model to review and validate, so the order is not enforced (see DP-1).

**Headless runs** (`pydantic_ai_pax/cli/headless.py`)
- `pax -p` loads plugins and runs one turn, then exits with 0 or 1.
- The text appears to go to the model as is, so `pax -p "/review"` may not run the command. **Not tested.** Step 1 tests it.

**Parts we can reuse** (`docs/harness/`)

| Need | Use | Caution |
| --- | --- | --- |
| Coding agent | `Coder` | Needs a workspace capability |
| Isolation | Docker and hosted sandbox workspaces | Some sandboxes keep the git token inside; see the Pax README, "Sandboxes" |
| Permissions | `Permissions` with rules and modes | Default mode is `full` |
| Budget | `SpendLimits` | Its in-memory store does not survive a restart |
| Completion check | `Goal(verify=...)` | Raises when retries run out, which fits DP-3 |
| "Run the tests" nudge | `RequireVerification` | Lets the run end unverified after `max_attempts`, default 2. Not a gate |
| Approval | Deferred tools | Ends the run and resumes it later with the answers |
| Crash recovery | `StepPersistence`, or a durable engine | Covers one agent run, not a job across several pushes |
| Reading GitHub | `GitHub(read_only=True)` | GitHub only |

**Not provided, so we build it:** gate before effect, effect keys, a journal per job across runs, one run per job.

## GitHub Agentic Workflows (gh-aw)

Runs an agent read-only in a container and posts through separate jobs called safe outputs. Attractive, but GitHub only. Not used, because the owner may move to a self-hosted GitLab.

## GitLab

From general knowledge, **not verified**. Check against the owner's version:
- Inline merge request comments need base, start and head commits.
- The default CI job token usually cannot post comments, so the bot needs its own token.
- Self-hosted servers often need a configurable URL and a private certificate authority.

## Lessons from other review tools

| Tool | Lesson |
| --- | --- |
| Codex | The reviewer runs in a restricted child session. An interrupted review returns no result, not zero findings. |
| oh-my-pi | One frozen diff feeds every step. Excluded files are recorded with a reason. Reviewers trace new values to the code that consumes them, outside the diff. |
| pi-review | State is appended to the session and cleared only after a transition succeeds. Ends with callouts for the human reviewer. |
| Claude Code Review (docs only) | Find, verify, rank, post. A finding stays open across pushes until judged fixed or dismissed. Review rules never come from the pull request. |
| PR-Agent | Separates host-only settings from settings a repository may change. |
| reviewdog | The severity threshold sets the exit code. |
