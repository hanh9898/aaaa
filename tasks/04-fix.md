# Step 4: fix plugin

**Read:** `docs/design-principles.md`, "Parts we can reuse" in `docs/findings.md`.

This step may add general concepts to core: a writable sandbox, waiting for a person or an event, and child jobs. It may not add anything specific to fixing bugs.

## Pipeline

```
reproduce -> write patch -> gate: tests -> gate: review (child job) -> open draft
                 ^               |
                 +---- fail -----+   within the budget
```

## Rules for this workflow

- The new test must fail on the base commit and pass with the patch, for the reason given in the issue.
- Existing tests may not be deleted, skipped or loosened. If one is wrong, stop and ask.
- Cannot reproduce means `unknown`: comment what was tried, open nothing.
- Only draft changes. Never merge, never push to the default branch.
- Untrusted code runs in a sandbox without forge or model credentials.

## Do

1. Choose the sandbox with a small experiment: does it hide credentials, limit the network and work where the bot will run?
2. Add waiting to core: a stopped job resumes after a restart and has a deadline.
3. Build the pipeline, calling review through core rather than importing it.
4. Try it on 5 bugs that were already fixed, starting from the commit before each fix.

## Done when

- [ ] G-6 is measured on those 5 bugs, and the owner has compared the patches with the real fixes.
- [ ] Tests cover DP-7, DP-9 and DP-11 for this workflow.
- [ ] Stopping the process at every step and resuming gives the same result with no duplicate effect.
