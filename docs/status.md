# Status

Keep this file under one page. Replace stale lines instead of appending.

**Current step:** 0, not started (`tasks/00-baseline.md`).

| Step | State | Result |
| --- | --- | --- |
| 0 Baseline | not started | |
| 1 Review plugin | not started | |
| 2 Forge connector | not started | |
| 3 Triage plugin | not started | |
| 4 Fix plugin | not started | |

## Open questions for the owner

1. **GitHub or GitLab first?** The owner may move to a self-hosted GitLab. If that is months away or less, build the GitLab connector first. Blocks step 2 only.
2. **Which repository supplies the test pull requests?** Blocks step 0.
3. **May code leave the network?** Decides whether a hosted model can be used. Blocks the paid runs in step 0.

## Notes for the next session

- `reference/rv` passed its 14 tests with a scripted model. It has never run against a real model or a real pull request.
- The design principles are drafts. The owner has seen them but has not confirmed them one by one.
