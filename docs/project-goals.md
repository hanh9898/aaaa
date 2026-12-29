# Project goals

Agreement: **draft**. Targets marked `proposed` need the owner's confirmation.

| ID | Type | Metric | Baseline | Target | Measured by |
| --- | --- | --- | --- | --- | --- |
| G-1 | improve | Share of known bugs found on the evaluation set | UNMEASURED | proposed: not below the `rv` baseline | step 0 script |
| G-2 | guardrail | Share of reported findings judged wrong by a person | UNMEASURED | proposed: not above the `rv` baseline | owner labels each finding |
| G-3 | guardrail | Median model cost per review, in USD | UNMEASURED | set after step 0 | usage reported by the run |
| G-4 | guardrail | Duplicate comments after running the same job twice | UNMEASURED | 0 | connector test |
| G-5 | guardrail | Lines changed in `core/` to add the `triage` workflow | UNMEASURED | 0 | `git diff --stat` in step 3 |
| G-6 | improve | Share of `fix` runs whose test failed before and passed after | UNMEASURED | set in step 4 | gate result in the journal |

## Conditions

- Same evaluation set, same model name and same commit pins for every comparison.
- Model output varies: run each case three times and report the median and the range.
- Fix the scoring rule before the first run. Record failed runs as failed, not as missing.

## Latest measurements

None.
