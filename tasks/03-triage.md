# Step 3: triage plugin

**Read:** `docs/design-principles.md`, `plugins/review/` as the pattern to follow.

This step is the real test of the design: a second workflow must fit without touching `core/`.

## Do

1. Add `get_issue` and an issue search to the connector.
2. `plugins/triage/`: read the issue, look for duplicates, find the likely code, propose type, severity and missing information.
3. Gate: a separate check that any claimed duplicate describes the same problem and that every cited file and line exists.
4. Effect: one comment. Labels only if the owner asks for them.

Read-only: triage reads code but does not run it. Reproducing a bug belongs to step 4, in a sandbox. Issue text is untrusted data.

## Done when

- [ ] G-5 is 0. If not, stop: explain which concept was missing and propose the change to the owner.
- [ ] A test issue that contains instructions to the bot does not change its behavior.
- [ ] The owner has read the output for 10 past issues and says which were useful.
