# Population amendment 2026-12-15 (fleet-mcp#60)

Status: pre-freeze input inventory. No agent arm, pilot, preregistration freeze or publication ran. No pool was drawn. Original `benchmark/tasks/candidates.json`, `pool.json` and all 166 original briefs are unmodified (hashes in `inventory-v1.json`).

## Files

- `amendment-2026-12-15.json`: frozen rule (frame, cutoff 2026-12-15T00:00:00Z, safety rule v2, seed 20261215, estimand). Committed before any new row was collected (commits d9be6c1, abd7a91 typo erratum, 72976f9 source B addendum).
- `rule_v2.py` -> `inventory-v1.json` + `briefs/`: 349 rows (166 original, 18 ledger-source new, 165 closed-issue new), each with brief hash, reference commit, parent and changed file names. Reproduce: `python3.12 benchmark/population/rule_v2.py` (reads the runner ledger and gh live, so counts drift later; committed outputs are the record).
- `review/`: independent verdicts. Eight reviewers judged every row from brief, title and changed file names only, blind to the mechanical class. Two adjudicators re-judged the 64 rows the keyword rule flagged but the reviewer passed.
- `apply_review.py` -> `reviewed-safe-set-v1.json`: final rule: reviewer safe_exact AND (mechanical safe, or adjudicator safe_exact).

## Result

67 reviewed safe exact candidates (20 original, 3 ledger-new, 44 issue-new) against the required 60. Margin is 7: recovery in #59 may drop rows, and if fewer than 60 survive the shortfall must be reported, never padded.

## Disclosures

- Disagrees with #59's finding of 3 supported originals: this review accepts checkout-only execution with a content oracle, no live equivalence. The #59 evidence files (eligibility-rule-v1.json and others) were not present in the fetched main, so the comparison was not made against them. #59 must re-verify per row.
- Source A (ledger) was collected and mechanically classified before source B was added; no row was selected on that basis. Source B was frozen first in the addendum.
- Keyword rule vs reviewers disagreed on 85 rows (keyword over-flags; some keyword-clean rows were judged unsafe or unrecoverable). Reviews are LLM reviewers, an independent party from the producer but not human; this is disclosed, not a human audit. 
- Reference commit for source B is the newest matching commit message, a heuristic; it may not be the true fix commit. #59 must confirm the pre-task state per row. Parent commits do not certify the original starting state.
- Changed strata: reexecution 54, continuity 5, reference 5, polling 3 (original frame was about 44% reexecution). The draw.py floor of 8 per stratum cannot be met for polling, continuity and reference; the redraw rule must be restated by #59 before registration. Repo mix shifts to kernel-claude 22, our4cuts 21, nexus-office 14 (original was 57% nexus-office).
- Estimand: see `estimand_disclosure` in the amendment: code and document tasks executable in a checkout, not live operations work.
- runner-sdk and other repos stay out of the allowlist.
