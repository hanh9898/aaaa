# Step 0: evaluation set and baseline

**Why first:** without numbers, every later prompt or design change is a guess.

**Read:** `docs/project-goals.md`, `reference/rv/README.md`.
**Needs from the owner:** a repository, and approval for paid model runs.

## Do

1. Collect about 20 merged changes from the owner's repository. Aim for 14 that introduced a bug fixed later and 6 clean ones. A fixing commit whose blame points at the change is good evidence.
2. For each, store in `evals/cases/<id>.json`: base commit, head commit, and the known bugs as file, line range and one-sentence description. Use commit hashes, not branch names.
3. Show the owner the list and let them correct it. Do not label cases from the bot's own output.
4. Write the scoring rule in `evals/README.md` before running anything: when does a finding match a known bug?
5. Write `evals/run.py`: it runs a reviewer command on every case and saves the raw output. Try it with a scripted model first.
6. With approval, run `rv` three times per case. Fill in G-1, G-2 and G-3.

## Done when

- [ ] The owner has confirmed the cases.
- [ ] The scoring rule was committed before the first real run.
- [ ] Baselines for G-1 to G-3 are in `docs/project-goals.md`, with date, commit and model.

**Cheaper fallback:** if history is thin, use 8 cases and say that the numbers are weak.
