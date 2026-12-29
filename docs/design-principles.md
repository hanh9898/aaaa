# Design principles

Status of all entries: **draft**, until the owner confirms them.
Priority when two conflict: ask the owner, and record the answer here.

| ID | Rule | Rejects | Checked by |
| --- | --- | --- | --- |
| DP-1 | Order is enforced by code. A plugin exposes one tool that runs its whole pipeline. | A prompt that asks the model to "review, then verify, then post". | Test: the pipeline runs in order with a scripted model |
| DP-2 | Nothing leaves the system without a passing gate directly before it. | A connector call from plugin code that bypasses core. | Core only accepts an effect with its gate result |
| DP-3 | Gates return `pass`, `fail` or `unknown`. `unknown` never counts as `pass`, and no verdict is never shown as zero findings. | Treating a timeout or a parse error as "no bugs". | Test per failure path |
| DP-4 | The producer does not grade its own work. | One agent that both finds bugs and scores them. | Separate run with a fresh context |
| DP-5 | The input cannot change the rules that judge it. Read guidelines and config from the base commit. | Reading `REVIEW.md` from the pull request branch. | Test with a branch that edits its own rules |
| DP-6 | Every step of a run reads the same pinned commits. | Reading files from the working directory, or a live diff from an API. | Tools read git objects |
| DP-7 | A step holds only the permissions it declares. Forge tokens exist only where effects run, never near the model or untrusted code. | One token in the environment of the whole run. Triage with write access. | Review, plus a test that the worker environment has no token |
| DP-8 | Every effect has a stable key. Repeating a run changes nothing. | Posting again after a retry. | Test: run twice, count effects |
| DP-9 | Every loop has a budget of attempts, cost and time. Hitting it gives `unknown`. | "Keep trying until the tests pass". | Test with a gate that never passes |
| DP-10 | One run per job. A newer run cancels the older one. | Two pushes producing two sets of comments. | Test with two runs of one job |
| DP-11 | State is rebuilt from an append-only journal. | State that lives only in memory. | Test: stop midway, resume |
| DP-12 | Core contains no word from a workflow or a forge. | A `Finding` or `pull_request` type in `core/`. | Search in CI: `finding`, `issue`, `diff`, `github`, `gitlab` |
| DP-13 | Use what Pydantic AI, the Harness or Pax already ships before writing our own. | A custom plugin loader, CLI framework or permission system. | Review against `docs/findings.md` |

DP-13 yields to DP-2 and DP-3: a shipped feature that lets unverified work through is not a substitute for a gate.
