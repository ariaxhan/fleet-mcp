# Fleet MCP: full report (deliverable 1)

Status: PROVISIONAL, NOT CERTIFIED. Results below were scored by the frozen scorer (`benchmark/harness/fleetbench.py score`) and re-derived numerically by an independent verifier (task #37), whose receipt `benchmark/verification/receipt.md` (2026-12-15) is **NOT CERTIFIED** on archive completeness (151 of 160 active runs lack complete archive-index entries). Gate G3 is unmet, so no number here is a final claim. Primary efficacy (H1 tokens) is **UNPROVEN**. See `paper/manuscript.md` Sections 5 to 9 and `paper/evidence-map.csv`.
Numbers are taken from `report/scored.json`. Its `phase`, `preregistration`, and `verification` fields are stale (still read Phase 0, PENDING); they are not edited here because the paper cites its sha256 `8069fef1865727e8fd6313f14ffcb73681bdcebaa213103225286f5c557232f6`. The authoritative provenance is the table below.

Scope: personal-project corpus only. No TBS data, repos, issues, or MCP content.

## Provenance

| Item | Value | Evidence |
|---|---|---|
| Preregistration tag | `bench-prereg-v1` frozen (RFC 3161 token 2026-12-15T02:38:48Z), amended once as `bench-prereg-v2` (harness only) | `benchmark/amendment-v2.md` |
| Preregistration SHA-256 | `e94da546db17ac771187e41160060e0916986db5a05c713034e9a7aa81418869` | tag at commit `de040a1938d1040a07aa15f66ce880d89375721f` |
| Independent verification | NOT CERTIFIED (scorer rerun byte-identical, H1/H2 re-derived; archive incomplete) | `benchmark/verification/receipt.md` |
| Raw data archive | 160 active runs R201 to R360, 151 not fully reconciled in the archive index | `benchmark/data/runs/` |

## 1. Four outcomes

Estimand (primary): mean of per-task log ratios (with minus without), back-transformed to percent change; BCa bootstrap 95% CI primary, paired t-interval robustness check; Holm correction on key secondaries (docs/execution-plan.md R5).

| Outcome | Metric (hypothesis) | Control | Treatment | Abs. diff | Rel. % change | 95% CI | N | Evidence | Status |
|---|---|---|---|---|---|---|---|---|---|
| Tokens | Total tokens per task, primary (H1) | 447,177 | 314,748 | -132,429 | -13.7% | -26.3% to -3.3% (BCa) | 47 of 50 pairs | `report/scored.json#H1` | UNPROVEN (below 20% bar; n 47; power rule asked 73, cap 50) |
| Speed | Wall-clock time per task, key secondary (H2) | 105.7 s | 88.4 s | -17.3 s | -11.6% | -19.8% to -2.6% | 50 | `report/scored.json#H2` | NOT MET (null against 15% bar; Holm p 0.028) |
| Accuracy | Outcome correctness, non-inferiority (H4) | 41 of 50 | 38 of 50 | -6.0 pts | n/a | -33.3 to 22.0 pts | 50 | `report/scored.json#H4` | UNPROVEN |
| Reliability | State-check and re-fetch calls (H3); dead-credential launches (H5); sleep commands (H7) | H3 2.14 | H3 2.16 | +0.02 | +0.9% | -0.28 to 0.26 | 50 | `report/scored.json#H3,H5,H7` | H3 NOT MET; H5 PENDING; H7 zero observed (upper bound 0.058), UNPROVEN as a zero rate |
| Adoption (context) | Recall adoption in with-arm sessions (H6) | n/a | 22% | n/a | n/a | 11.5% to 36.0% | 50 | `report/scored.json#H6` | NOT MET (80% target) |

Bars (preregistered targets, not results): H1 point estimate at least 20% reduction AND 95% CI excludes 0 (this establishes improvement with a target-sized point estimate, not that the true reduction is at least 20%); H2 at least 15% AND CI excludes 0; H3 at least 50% (exploratory); H4 with minus control within 5 percentage points; H5 and H7 zero, reported with a finite-sample interval, never as proof of a zero rate; H6 at least 80%.

## 2. Error rates, re-attempt rates, cost, wall time per task

| Measure | Control | Treatment | Abs. diff | Rel. % change | 95% CI | N | Evidence | Status |
|---|---|---|---|---|---|---|---|---|
| Error rate, re-attempt rate | see `report/scored.json` and `paper/manuscript.md` | | | | | | | raw run ledger | UNPROVEN in this report |
| Model cost per task | PENDING | PENDING | PENDING | PENDING | PENDING | PENDING | `costs[0]` | UNPROVEN |
| Benchmark compute cost, server operating cost | PENDING | PENDING | PENDING | PENDING | PENDING | PENDING | `costs[1]`, `costs[2]` | UNPROVEN |
| Wall time per task | 105.7 s | 88.4 s | -17.3 s | -11.6% | -19.8% to -2.6% | 50 | `report/scored.json#H2` | NOT MET |

Token breakdown (input, output, cache-read, cache-write, schema overhead in the with arm) is reported separately per R5 once runs exist.

## 3. Run completeness

| Cohort | Planned | Done |
|---|---|---|
| Pilot | 20 (10 x 2) | 20 captured |
| Confirmatory | 100 (50 x 2) | 100 captured |
| Repeatability | 40 | 40 captured (160 active runs total, R201 to R360) |

## 4. Null and adverse changes

Reported as results, never omitted. Any outcome whose CI includes 0 is listed here as null; any outcome where the treatment is worse is listed here as adverse, with its CI and N. None can be listed yet because no run exists.

## 5. UNPROVEN items and what it would take to prove them

- H1 to H7, error, re-attempt, cost, wall time (all): UNPROVEN or not met as shown in Section 1; runs now exist but verification is NOT CERTIFIED. Remaining proof steps: Proof requires: G0 then G2 (full-v1 acceptance matrix green), preregistration frozen at `bench-prereg-v1` with SHA-256 and a remote timestamp, pilot 10 x 2, confirmatory N from the pilot power computation (floor 30, cap 50 per arm), repeatability substudy, every run archived in the raw ledger, scoring script output in `report/scored.json`, and an independent verification receipt (G3).
- H4 accuracy non-inferiority: preregistered as likely UNPROVEN even after the full run, because a 5 percentage point margin cannot be shown with 30 to 50 paired binary outcomes. Proof requires its own power analysis from the pilot and a sample sized to it.
- H5 and H7 zero-event criteria: zero observed events cannot prove a zero rate. Proof is bounded: report zero with its finite-sample upper bound plus the fault-injection preflight results (expired, missing, unknown, mid-run-expiring credentials).
