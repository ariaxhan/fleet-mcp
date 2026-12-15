# Independent verification receipt

## Current verdict (2026-12-15, supersedes the 2026-11-22 prerequisite-failure receipt below): NOT CERTIFIED

Task: ariaxhan/fleet-mcp#37, K10. Efficacy claims stay UNPROVEN and unpublished. The numeric reproduction passes; certification fails on archive completeness (prereg section 13: "no result is claimed from a run whose raw data is missing", and every archive index hash, second copy and restore drill must be verified).

Verifier: a separate Claude lane session (attempt 735-1797340285). It did not run the benchmark, did not write the scorer, and has no stake in a positive verdict. Seed for the random sample (3701215735) was recorded in `benchmark/verification/k10/seed.txt` before the draw. Inputs: committed `benchmark/data` at HEAD d420dee, read-only; no TBS data touched.

| Check (prereg section 13) | Result | Evidence |
|---|---|---|
| Scorer rerun `fleetbench.py score --root benchmark/data` vs `report/scored.json` | PASS, byte-identical (sha256 `8069fef1865727e8fd6313f14ffcb73681bdcebaa213103225286f5c557232f6`); `--check` reports a match | command output this session |
| Counts exact (160 runs, 164 attempts with events, 80 with / 80 without, 20 pilot / 140 confirmatory, 50 task pairs) | PASS | `k10/indep-rederivation-output.json` |
| Random sample of 24 of 160 runs (26 attempts) re-derived without importing the scorer: token totals, input, cache-read and output from `turn.completed` usage, events sha256, arm vs expected-run ledger, command counts, verdict vs verifier stdout and its hash | PASS, 0 failures; interrupted attempts (R230, R314 attempt-1) correctly carry no tokens | `k10/independent_rederive.py`, output json |
| Independent recomputation of H1 and H2 from raw events (own BCa, frozen seed 20261123, 10000 resamples) | PASS: H1 n 47, mu -0.1476126713, pct -13.7235, BCa [-26.2545, -3.2897]; H2 n 50, mu -0.1232868191, pct -11.5990, BCa [-19.7292, -3.0886]; all equal the scorer at full precision (tolerances 1e-3, 0.1 pp) | `k10/independent_stats.py`, `k10/indep-stats-output.json` |
| H4 correctness cells (38 both, 3 control only, 0 with only, 9 neither; with 38/50, control 41/50) recounted from verdict files | PASS | this session |
| Judged correctness agreement floor | NOT APPLICABLE: programmatic verifiers only, no LLM judge (prereg section 13) | prereg |
| Chronology: bench-prereg-v1 RFC 3161 token (2026-12-15T02:38:48Z) and remote tag precede the first with run (R203 attempt-2, 2026-12-15T05:04:51Z); tokens verify OK with OpenSSL 4.1 (v1, v2, pilot-n) | PASS. Note: bench-prereg-v2 amendment (05:35:39Z) postdates pilot with run R203 attempt-2; this is disclosed in amendment-v2.md and R203 is a pilot run outside the confirmatory analysis | registration/ |
| Archive: `fleet_archive.py verify` | OK | this session |
| Archive: `reconcile` of required kinds per run | FAIL: 351 of 360 ledger rows incomplete, 151 of the 160 active runs R201-R360 (only R202, R205, R208, R210, R212, R214, R215, R218, R220 complete). The committed index holds entries for 20 runs, all pilot. Confirmatory raw evidence exists in the repo but has no archive index entries, second copy or restore drill covering it | `k10/archive-reconcile-2026-12-15.json` |
| Harness unit tests (bench_harness_test, bench_score_unscorable_test) | 17 pass | this session |

Other findings the report must carry: `report/scored.json` still reads `phase` "Phase 0 ... G0 not yet passed", preregistration `frozen: false`, `sha256: PENDING`, and verification `PENDING`; these fields are stale against the frozen tags and need updating by the producer. The H1 primary n is 47 of 50 (three pairs lost totals to interrupted attempts); the 50-pair sensitivity is already in `benchmark/analysis/confirmatory/`. The shipped H1 point estimate (-13.7%) misses the 20% bar and is UNPROVEN at N 50 (needs 73) per the existing analysis; this receipt changes none of that.

To reach CERTIFIED: finish the archive sweep so every run R201-R360 has all required kinds indexed with two verified copies, rerun `reconcile` (zero incomplete active runs), run a restore drill covering the confirmatory runs, rerun the three commands above on the final index, and update the stale `scored.json` fields. Then a verifier can reissue this receipt. A sweep process was still running on Studio at the time of this check; its output was not available.

---

# Prior receipt (2026-11-22, retained)

Date: 2026-11-22. Task: ariaxhan/fleet-mcp#37, K10.

**Verdict: NOT CERTIFIED. Efficacy: UNPROVEN. G3 remains unmet.**

This is a prerequisite-failure receipt, not completed statistical verification or a measured null effect. The issue must remain open. Assumption: the currently available repository evidence is the submission to verify; missing evidence is never reconstructed.

## Independence and scope

Verifier: the Codex session assigned issue #37 by the user. This session did not produce benchmark runs, the scorer, or reported measurements, and has no responsibility for a positive verdict. It only read the submitted evidence and wrote this receipt and its command capture. Benchmark-runner identity, formal assignment chronology, read-only archive access, and scorer provenance cannot yet be established. Preserve this assignment in the frozen verification plan before confirmatory execution; do not treat this receipt as proof of future operator independence.

Only Fleet MCP repository material and its assigned issue were inspected. No excluded system was contacted. No experiment, build, freeze, statistical analysis, or judged-correctness run was performed.

## Evidence inspected

- Inspected revision: `1f11d37bc32a7871edff53219768c6dfdba52305` (source: captured `git rev-parse HEAD`).
- Raw command outputs, exit statuses, timestamp, tracked-path inventory, missing-path inventory, and scored-file digest: [issue-37-evidence.json](issue-37-evidence.json).
- Submitted report input: [report/scored.json](../../report/scored.json), SHA-256 `7f546b909e8283e6f97b52ef0705fa391d37b3df559dace38e8e03f838ef3cde` (source: command capture). It explicitly describes revision phase, an unfrozen protocol, and pending measurements. Its completed-run fields are placeholders, not independently established archive counts.
- Local and remote tag inventories contain no `bench-prereg-v1` (source: command capture). No protocol hash or remote registration record is supplied by the scored input.
- No scoring entry point, raw-data index, expected-run ledger, task pool, metric contract, or archive locator is supplied in the inspected tracked tree (source: command capture and README target layout). Archive existence outside this submission is unknown.
- `python3 docs/report/build.py --check` passes (source: command capture). This verifies scaffold consistency only. It is neither a scoring rerun nor independent empirical verification. No benchmark test suite is configured in this revision.

## Acceptance disposition

| Acceptance | Result | Reason |
|---|---|---|
| Rerun scorer from archived data and compare | NOT PERFORMED | Scorer, provenance, archived raw data, and reproduction command absent. |
| Exact counts and derived-statistic tolerance | UNPROVEN | No independently countable run archive or frozen tolerance. Placeholder equality would prove nothing. |
| Independently re-derive random raw-metric sample | NOT PERFORMED | No eligible sampling frame, transcripts, assignments, or outcome artifacts. No seed or sample invented. |
| Judged-correctness agreement against frozen floor | UNPROVEN | No frozen rubric, pinned model, judgment records, agreement method, or floor. Applicability cannot be determined. |
| Receipt with verdict | RECORDED | This receipt records NOT CERTIFIED. |

Missing prerequisite artifacts are recorded evidence-availability failures. Whether experiment evidence was never collected or was lost is unknown without the expected-run ledger. Do not silently classify absence as successful capture or fabricate a replacement archive. No numeric mismatch can be asserted because no scoring comparison was possible.

## Required continuation

Honor gate ordering in `docs/execution-plan.md`. The producer must supply the frozen protocol and independently timestamped registration, scorer source revision and environment, one-command reproduction instructions, complete append-only archive index and ledger, accessible immutable raw artifacts and reported scored output. Confirm protocol chronology before any treatment run. Include the task-pool audit, verifier assignment, random-sample method, derived-statistic tolerance, judgment rubric/model, and agreement floor in the preregistration.

After all runs are captured, the separate verifier must rerun that scorer on read-only archive inputs, retain its output and comparison, independently sample and recompute transcript tokens, assignments and outcomes without importing the scorer, and report correctness agreement against the frozen floor. Record exact count differences and derived-statistic differences, including failures. Update this canonical receipt with raw-artifact links and a supported verdict. Do not mark the unfinished acceptance items complete or publish an efficacy claim from this receipt.

## Resumption audit, 2026-11-22

The previous attempt successfully committed and landed this receipt in `b6a1501311ab2966e1ee0037ea596f6306436a9c` and verified its remote content (source: supplied attempt log). Its subsequent `agentdb write-end` invocation omitted the required JSON argument and failed. That bookkeeping failure did not undo delivery. The final response also omitted the evidence dependency. Neither failure supplies the missing empirical verification.

Current inspection of `058a5ac` confirms the prerequisite failure persists (source: `followups` in [issue-37-evidence.json](issue-37-evidence.json)): the tracked benchmark tree contains only this verification material, the remote freeze tag is absent, and the report input still declares pre-collection pending results. The documented report drift check passes; it remains a scaffold check only. Acceptance dispositions above are unchanged.

Muse inbox ask `20261123T011132Z_932981`, from `runner:ariaxhan/fleet-mcp#37`, requests the owner-held read-only archive and complete verification submission when capture is complete. No reply has been verified. This is an upstream evidence dependency, not a credential failure or a request to bypass gates. Keep the task open until the scorer rerun, independent sample, comparison, and applicable agreement checks can actually be performed. No experiment was repeated, no evidence reconstructed, and no efficacy result published.
