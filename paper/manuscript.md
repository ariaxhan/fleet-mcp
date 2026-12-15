# Fleet MCP: A Protocol for Evaluating Shared Context and State in an Agent Fleet

**Author:** Aria Han (sole author). Muse provides drafting support.

**Status:** Working manuscript, results section filled 2026-12-15 (UTC) from scored output that an independent verifier re-derived numerically. The verifier's verdict is **NOT CERTIFIED** (archive completeness). Primary efficacy (H1 tokens): **UNPROVEN**. Not a final research publication; no claim here is certified.

**Scope:** Personal-project corpus and tasks only. No TBS data, repos, issues, or MCP content may be read, ingested, quoted, or served. Boundary tests must use synthetic excluded identifiers.

## Abstract

Repeated context retrieval, state polling, verification, and recovery may consume resources in agent workflows. Fleet MCP is a unified hosted interface for versioned context and live state. We ran a preregistered paired evaluation (protocol `bench-prereg-v1`, amended once as v2) of one model (`gpt-6.1-sol`, reasoning low, Codex CLI 0.163.0) on 50 personal-project task pairs, with and without Fleet MCP, after a 10-pair pilot. In the shipped scoring, the with arm used 13.7% fewer total tokens (BCa 95% interval -26.3% to -3.3%, n 47 of 50 pairs) and 11.6% less wall-clock time (interval -19.7% to -3.1%, n 50). The token result misses the preregistered 20% bar, and the pilot-derived power rule asked for 73 pairs against a cap of 50, so the primary token hypothesis (H1) is **UNPROVEN**. Wall-clock time did not meet its 15% bar. Correctness non-inferiority (H4) is **UNPROVEN** (with 38 of 50, control 41 of 50). Recall adoption was 22% against an 80% target. State-check calls did not fall. An independent verifier reproduced the scorer byte for byte and re-derived H1 and H2 from raw events, but could not certify the archive: 151 of 160 active runs lack complete archive-index entries. The verdict is **NOT CERTIFIED**, so none of these numbers is a final claim.

## 1. Introduction

A shared service could reduce repeated work across agents by serving immutable versions, deltas, cached checks, and state changes. It could also add schema tokens, network latency, stale state, and operational dependencies. Savings cannot be inferred from the existence of a cache or from repeated commands alone. Repetition may be necessary when source state changes.

The research question is whether Fleet MCP improves on the current personal-project workflow under controlled task and model conditions. The intended contribution is an auditable system evaluation, including null or adverse effects. This draft derives its section structure from [the original skeleton](skeleton.md), while replacing its affirmative title, retrospective implementation language, historical aggregate counts, and unverified data-availability statements. Historical aggregates are not a live control arm and are not carried into this manuscript as measurements.

## 2. Related work and evidence boundaries

The project documents describe command-line memory, programmatic outcome verification, and provenance-based certification as methodological precedents [@fleet-prd; @fleet-plan]. They do not establish Fleet MCP's efficacy. Comparative claims about external systems await direct source review and pinned reuse records. No external performance comparison is asserted here.

The original skeleton mixes historical observations with proposed experimental targets. This manuscript reports no historical quantitative result: scope approval, raw provenance, and independent verification would be needed before importing one. Published literature and benchmark reuse should be documented separately from experimental evidence; a bibliography entry alone does not certify a measurement.

## 3. Proposed system

The proposed Context side serves exemplars, lessons, issue context, and briefs as versioned resources. The proposed State side serves jobs, flights, verification, renders, and handoff state. Both use a shared content-addressed store, version registry, change feed, cache, and delta layer [@fleet-prd]. Cloudflare hosting and a Studio connector are the planned deployment boundary [@fleet-plan, Section 3.1]. These are design descriptions, not observed capabilities.

The revised PRD v2 contract binds cached results to complete computation identities, distinguish observation time from serving time, enforce freshness requests, preserve historical snapshots, and make state updates and feed events transactional. The connector must enforce a personal-only source allowlist before upload. Credential material stays local; only bounded liveness attestations leave the machine. Durable acknowledgements, reconciliation, idempotency, and explicit offline behavior are required design properties. The sidecar is outbound-only, with bounded typed local jobs rather than a general remote shell. Pure byte checks run server-side; workspace checks run locally and push results bound to tree, suite, and environment identity. Render always observes the live page and deduplicates screenshots afterward; a cache hit never substitutes for observation [@fleet-prd, Sections 2.6 and 7.5]. Platform proof and deployed acceptance receipts belong in the final system description after the relevant gates pass.

## 4. Methods, proposed before collection

### 4.1 Authority and chronology

The revised PRD v2 incorporates the execution plan resolutions. This manuscript follows those contracts, particularly the primary log-ratio endpoint, bootstrap interval, single-model judge rule, and cold-cache default [@fleet-plan, Sections 3.1 and 8]. It does not itself freeze a protocol or pass G0. Revised PRD alignment and owner sign-off remain required before building.

Before the first treatment run, including the pilot, freeze the protocol as `bench-prereg-v1`: commit, tag, SHA-256, and a remote timestamped registration record. Freeze the task pool, ranked draw order and seed, prompts and arm delta, model and CLI identities, reasoning configuration, limits, server revision, starting snapshots, metric definitions, exclusions, power rule, analysis plan, verifier assignment, and numeric tolerances. A local tag alone establishes identity, not independently trustworthy chronology. No freeze is claimed in this draft.

### 4.2 Tasks and intervention

Use real personal-project tasks with recorded briefs and independently verifiable outcomes. The planned ranked pool has at least 60 tasks, with 10 pilot tasks disjoint from up to 50 confirmatory tasks. These are design sizes, not observed sample counts (D01 in `evidence-map.csv`). Stratify by waste class, use the recorded mechanical selection rule, and obtain an independent representativeness audit before freezing.

For each task, compare a fresh agent using the existing workflow against a fresh agent using that workflow plus Fleet MCP. Keep brief, initial state, model, limits, and baseline command-line memory access identical. Randomize arm order and block or randomize scheduling to address shared-worker contention. Isolate fixtures, deployments, checkpoints, and memory writes across arms. Do not let pilot learning modify the confirmatory corpus. Snapshot both baseline memory and treatment corpus.

Use Codex solo, with the exact model identity and client configuration frozen. If the provider changes, stop the affected cohort, preserve all data, and retain the pinned snapshot or amend and restart the affected paired cohort. Do not pool model versions. Where immutable identity cannot be established, disclose that limitation and withhold model-controlled claims.

### 4.3 Cache conditions and measurement

The planned primary condition resets KV, verification, and render caches before each run. Record reset receipts, cache hits and misses, and origin run IDs. Warm-cache reuse is a separate descriptive factor and must not be pooled into the primary estimate.

Record input, output, cache-read, and applicable cache-write tokens separately. Normalize raw usage into disjoint uncached input U, cache-read R, cache-write W, and output O; primary total T = U + R + W + O across all attempts. If inclusive input I already contains R and W, T = I + O. Never double count cached input or inclusive reasoning output. Validate and archive the provider-field mapping before the pilot; unresolved accounting blocks analysis [@fleet-prd, Section 8.1]. Include tool schemas and tool-response overhead. Capture elapsed task time and tool time, calls by type and class, errors, adoption, independently verified correctness, reliability, model cost, and allocated server cost. Freeze units, denominators, capture sources, missing-data rules, aggregation, and interval methods in `benchmark/metrics.md` before collection. That file is a required future artifact, not an existing citation.

Accuracy includes binary correct completion and any separately defined graded score, with task-specific acceptance rubrics and programmatic checks where possible. Report percentage-point differences as well as relative changes where defined. Reliability is completion within fixed time and attempt budgets. Keep first-attempt success, eventual success, tasks needing another attempt per tasks started, extra attempts per all attempts, and attempts per completed task distinct. Separate deaths, authentication failures, timeouts, stale results, and infrastructure failures. Error rates require explicit call or task denominators. Zero denominators produce undefined values with reasons, never fabricated savings.

### 4.4 Cohorts and stopping rule

The design specifies a pilot of 10 paired tasks (20 runs), a confirmatory floor of 30 paired tasks (60 runs), a cap of 50 paired tasks (100 runs), and a repeatability substudy of 10 confirmatory tasks with two extra runs per arm (40 additional runs). The minimum planned total is 120 runs. These are design decisions, not collected observations (D01).

Keep pilot data separate. Validate instrumentation, estimate pilot variability, and compute confirmatory N using the frozen power rule with an upper confidence limit of pilot SD or preregistered inflation. Target power is 80% at two-sided alpha 0.05 (D02). Freeze N before viewing confirmatory outcomes. The floor is a design decision, not a guarantee of interval quality. If the cap is insufficient, report the affected effect as UNPROVEN with required N; do not continue until significance appears. Preserve aborted runs, timeouts, failures, and exclusions in the expected-run ledger. Apply only exclusions defined before outcomes were observed.

### 4.5 Endpoints and inference

For positive total-token values, define each task's log ratio as `log(T_with / T_control)`. The primary estimand is the mean task log ratio, back-transformed as `100 * (exp(mean_log_ratio) - 1)` for signed percent change. Negative values indicate reduction. Report reduction as the negative of signed change and reverse interval endpoints accordingly. Zero or missing token values require the frozen handling rule; no post hoc offset or silent deletion is allowed.

Use a 95% BCa bootstrap interval as primary and the paired t-interval on log ratios as robustness analysis (D02). Resample whole task pairs with the frozen seed and 10,000 resamples (design decision, D02). A degenerate BCa interval is an analysis failure; the robustness interval cannot replace it for primary success. Only first paired runs enter primary inference. Repeatability uses the PRD mixed model with arm, order and scheduling-block effects, task intercept and task-specific arm effects, and residual run variance. Use task-cluster bootstrap intervals. If singular or nonconvergent, report descriptive within-task-arm variances and paired task means with task bootstrap intervals; label model decomposition UNPROVEN [@fleet-prd, Section 8.4]. Report per-task outcomes and variance as well as aggregates.

The token target is a reduction point estimate of at least 20% with an interval excluding no improvement (D03). This supports improvement with a target-sized estimate, not a true reduction of at least 20% unless the interval supports that stronger claim. Wall-clock and correctness are key secondaries with Holm correction; other thresholds are exploratory. Apply Holm familywise alpha 0.05, comparing ordered p-values with 0.025 then 0.05 (design decisions, D02). Report raw and adjusted p-values and decision-compatible bounds [@fleet-prd, Section 8.4].

The elapsed-time reduction target is 15%; the state-check and re-fetch call reduction target is 50%; the correctness non-inferiority margin is 5 percentage points; recall adoption targets 80% of treatment sessions; dead-credential launches and sleep loops target zero (D03). These are proposed thresholds, not results or proof of preregistration. Correctness uses the exact unconditional paired-binomial procedure specified in PRD Section 8.4, with frozen optimizer and validation cases. Report paired discordant cells and the with-minus-control interval; require the conservative Holm-compatible one-sided 97.5% lower bound strictly above -0.05 and report the adjusted test decision (design decisions, D03). Freeze separate power simulations before runs. A small point difference does not demonstrate non-inferiority. Zero observed events require denominators and finite-sample intervals and do not prove a zero population rate.

### 4.6 Replays and outcome verification

Deterministic replays R1 through R7 cover exemplars, issue context, verification, fleet state, handoff, briefs, and recall (D04). Approve each input's personal-project provenance before use; rebuild out-of-scope inputs from authorized material. Include output and schema overhead, check source changes where hashes exist, and label simulated time explicitly. Exact replay counts are mechanism upper bounds, not causal agent-effect estimates. Verify and archive replay inputs and outputs independently.

Use programmatic correctness checks wherever possible. Where judgment is required, use the same pinned Codex model under a separate operator with a frozen rubric and arm-blinded artifacts where feasible. Record agreement and its preregistered floor; insufficient agreement makes judged correctness UNPROVEN. The verifier must be independent of the producer and assigned before confirmatory execution. It must rerun scoring from archived data, match counts exactly and derived statistics within frozen tolerances, and independently rederive a random sample of raw metrics without using the scoring script. A manuscript review is not that verification receipt.

## 5. Writing gates and contemporaneous record

This is the initial pre-collection entry, dated 2026-11-22. Repository inspection found the skeleton and planning documents, but no `benchmark/` archive, scoring output, `bench-prereg-v1` tag, or independent verification receipt at the source revision recorded in the README. No collection or scoring was performed for this writing entry. This observation does not certify the absence of runs outside the repository.

- Before collection: complete scaffold and methods, reconcile against PRD v2, then link the freeze record. Current state: provisional scaffold only.
- After pilot: write pilot findings only from verified scoring, record dated amendments without replacing the original protocol, and link the frozen confirmatory N. Current state: UNPROVEN, no pilot evidence available here.
- During each batch: append a contemporaneous entry below with UTC time, phase and batch IDs, protocol tag and hash, run-ledger range, archive acknowledgements, analysis revision, verified-output IDs if available, anomalies and missing evidence, and amendment links. Record operational observations separately from efficacy claims. Do not reconstruct notes retrospectively.
- After independent verification: generate figures and tables from archived measurements and verified scoring, link receipts, then write final results and discussion. Current state: UNPROVEN.

2026-11-23 (UTC), PRD v2 alignment: Updated the proposed system and methods against `dfd8900`, including outbound-only sidecar jobs, always-observe Render, disjoint token accounting, task-pair bootstrap, repeatability model and fallback, and Holm-compatible correctness inference. Revision issues #2 through #10 are closed on GitHub, but issue closure does not supply the owner-reserved G0 sign-off. No freeze, run, measurement, or certification is asserted. This is a pre-collection editorial entry, not a batch note.

### Batch notes

No batch entry is claimed. The next entry must be written during an actual batch and identify its primary evidence. Empty templates do not establish contemporaneous writing.

### Dated manuscript amendments

2026-11-22: Created a neutral pre-collection manuscript from the skeleton's topic structure. Applied execution-plan statistical resolutions, removed unsupported retrospective claims and mixed-scope historical measurements, and separated planned sample sizes from results. This is an editorial amendment, not a preregistration amendment or G0 sign-off.

2026-11-23 (UTC): Rechecked the submission after the earlier draft landed. The [pilot readiness record](../docs/pilot-status.md) reports NOT RUN; the [confirmatory readiness record](../docs/confirmatory-status.md) reports NOT RUN. The separate verifier's [receipt](../benchmark/verification/receipt.md) records **NOT CERTIFIED**, a prerequisite failure rather than a measured null effect. These are readiness and verification records, not experimental observations or batch notes. The receipt does not authorize filling result panels. The remote tag lookup still supplies no `bench-prereg-v1`. No experiment was executed by this continuation.

2026-12-15 (UTC), results gate: The preregistration `bench-prereg-v1` was frozen with an RFC 3161 token (2026-12-15T02:38:48Z) before the first with run (R203 attempt-2, 05:04:51Z). Amendment `bench-prereg-v2` (05:35:39Z) changed the execution harness after that pilot run and is disclosed in `benchmark/amendment-v2.md`; it changed no hypothesis, estimand, threshold, or analysis rule. The pilot (20 runs, 10 pairs), confirmatory pairs (50 tasks) and repeatability runs (40 extra) were captured, 160 active runs in total (R201 to R360), scored by the frozen scorer, and independently re-derived by a separate verifier (task #37, K10). This entry is written after the fact from the committed receipts; no contemporaneous batch notes were kept by this manuscript, so the operational record is the deviation files listed in Section 6.6. The writing gate for results was applied as follows: numbers below come only from `report/scored.json` (sha256 `8069fef1865727e8fd6313f14ffcb73681bdcebaa213103225286f5c557232f6`) and the committed analysis files, and the verifier receipt is NOT CERTIFIED, so results are reported as provisional and primary efficacy as UNPROVEN.


## 6. Results

Provenance for every number in this section: protocol `bench-prereg-v1` (tag at commit `de040a1938d1040a07aa15f66ce880d89375721f`, preregistration.md sha256 `e94da546db17ac771187e41160060e0916986db5a05c713034e9a7aa81418869`) as amended by `bench-prereg-v2`; raw artifacts under `benchmark/data/runs/` (run IDs R201 to R360); analysis revision: repository commit `2b501bdcbc9bbc3a84de2e024ba0bc15b010f82a`, scorer `benchmark/harness/fleetbench.py score --root benchmark/data`; scored output `report/scored.json` sha256 `8069fef1865727e8fd6313f14ffcb73681bdcebaa213103225286f5c557232f6`; verification receipt `benchmark/verification/receipt.md` (2026-12-15), verdict **NOT CERTIFIED**. Claim-level mappings are in [evidence-map.csv](evidence-map.csv). Table 1 and Figure 1 are generated by [make_figures.py](figures/make_figures.py) from `report/scored.json`.

### 6.1 What the verifier did and did not establish

The verifier (a separate session that did not run the benchmark or write the scorer) reran the scorer and obtained a byte-identical `scored.json`; confirmed the counts (160 runs, 164 attempts with events, 80 with and 80 without, 20 pilot and 140 confirmatory, 50 task pairs); re-derived a seeded random sample of 24 of 160 runs from raw events without importing the scorer, with 0 failures; independently recomputed H1 and H2 with its own BCa implementation, matching the scorer; and recounted H4 cells from verdict files. It could not certify, because 351 of 360 ledger rows lack complete archive kinds and 151 of the 160 active runs are unreconciled in the archive index (only 20 pilot runs are indexed). The preregistration forbids claiming a result from a run whose raw data is missing, and the raw evidence for the confirmatory runs does exist in the repository but is not yet covered by archive indexing, second copies, and a restore drill. We therefore report the numbers as scored and numerically reproduced, not certified.

### 6.2 Primary endpoint and key secondaries (confirmatory, 50 assigned pairs)

| Outcome | Control | With Fleet MCP | Change | 95% interval | n | Status |
|---|---|---|---|---|---|---|
| H1 total tokens per task (mean) | 447,177 | 314,748 | -13.7% | BCa -26.3% to -3.3% | 47 | **UNPROVEN** |
| H2 wall-clock per task (mean) | 105.7 | 88.4 | -11.6% | BCa -19.7% to -3.1% | 50 | bar not met; Holm adjusted p 0.028 |
| H3 state-check and re-fetch calls | 2.14 | 2.16 | +0.9% | -0.28 to +0.26 calls | 50 | not met (exploratory) |
| H4 correct completion | 41 of 50 | 38 of 50 | -6.0 points | -33.3 to +22.0 points | 50 | **UNPROVEN** (Holm adjusted p 0.76) |
| H6 recall adoption (with arm) | n/a | 22% | n/a | 11.5% to 36.0% | 50 | not met (target 80%) |
| H7 sleep commands (with arm) | n/a | 0 | n/a | upper bound 5.8% | 50 | zero observed; not proof of a zero rate |

Means in the H1 and H2 rows are arithmetic means of raw values; the change and interval are for the mean task log ratio, back-transformed, as preregistered. The `outcomes[]` field for H2 in `scored.json` holds the paired t interval (-19.8% to -2.6%); the BCa interval above is taken from the cohort summary and is the one the verifier reproduced. H5 (dead-credential launches) has no fault-injection opportunities recorded (0 files, 0 opportunities) and stays PENDING and **UNPROVEN**.

**H1 is UNPROVEN, and the reasons are specific.** (1) The point estimate (-13.7%) is below the 20% reduction bar, although its interval excludes zero. (2) Three pairs (`ariaxhan_nexus-office-2066`, `ariaxhan_kernel-claude-17`, `ariaxhan_kernel-claude-33`) have no usable total because the frozen scorer returns no total when any attempt of a run has no usage events (interrupted attempts R230, R314 attempt-1, and R222 attempt-2 in the deviation record), so n is 47 of 50. (3) The sensitivity analysis over all 50 pairs, using the terminal successful attempt, gives -13.2% (BCa -25.2% to -3.6%, paired t -23.7% to -1.4%); it is labeled sensitivity and does not replace the primary. (4) The pilot-based power computation (pilot SD of log ratio 0.404, planning SD 0.414, upper 95% limit 0.681) required 73 pairs for the preregistered claim against a cap of 50, so the design could not prove a target-sized effect at the planned N. The token intervals say the true change is plausibly anywhere from a small reduction to a reduction of about a quarter. They do not support a reduction of at least 20%.

**Token composition (with arm, mean per attempt-set, as scored).** Uncached input 25,614 (without: 29,182), cache read 282,105 (458,645), cache write 0 (0), output 2,559 (3,054). These component rows come from `cohorts.confirmatory.token_components` and use the scorer's per-arm means over all assigned pairs, so they do not reconcile exactly to the 47-pair H1 means above. No decomposition into schema overhead versus savings is claimed.

**H4.** Cells: 38 correct in both arms, 3 correct in control only, 0 correct in with only, 9 correct in neither. Non-inferiority within 5 points was preregistered as likely UNPROVEN at this N and is UNPROVEN. The data show no case where only the with arm succeeded and three where only the control did. We do not claim equal accuracy, and the interval is compatible with a substantial loss.

### 6.3 Pilot (10 pairs, variance and harness validation only)

The pilot is not pooled with confirmatory data. Its token result went the other way: with 309,811 versus control 298,289 mean tokens, +17.3% (BCa -8.5% to +46.9%, n 10), a null result. Its wall-clock change was +0.7% (BCa -14.0% to +14.0%). The pilot variance fed the power rule (Section 6.2). R203 attempt-2 is a pilot with run that predates amendment v2, is flagged as incomplete capture and unverified isolation, and is retained, not replaced.

### 6.4 Repeatability substudy (10 tasks, 60 runs, not pooled with primary)

Paired task means give -17.5% total tokens (bootstrap 95% interval -33.7% to -3.8%, 10 tasks). The mixed-model fit is singular (task-by-arm correlation -1.0), so the variance decomposition between run noise and task-by-arm effects is **UNPROVEN**; the descriptive fallback is reported instead: within-task, within-arm variance of log tokens was 0.081 (arm 0) and 0.042 (arm 1). Repeat runs are not independent tasks and are not added to the confirmatory N.

### 6.5 Costs and replays

Model cost per task, benchmark compute cost, and server operating cost are PENDING in `scored.json` and **UNPROVEN**. No deterministic replay result is reported here; none is in the scored output.

### 6.6 Deviations and operational record

All are preserved and none was removed from intent-to-treat data: R203 attempt-1 prelaunch failure and attempt-2 isolation and log-capture deviation (`benchmark/amendment-v2.md`); R230 to R232 overlapping driver and SIGTERM, missing `node_modules` causing prelaunch cache-reset failures in with-arm runs R222, R224, R229, R231, relative `--work` path in R225, tag-fetch refusals for R311 and R313, and operator interruptions of R314 and R222 (`benchmark/verification/confirmatory-deviation-R230-R232.md`). No agent outcome was observed in the prelaunch failures. Stale fields in `scored.json` (phase text, `frozen: false`, `sha256: PENDING`, verification PENDING) disagree with the frozen tags and the receipt; they are a producer defect, flagged by the verifier, and do not change the measured values.

## 7. Discussion and limitations

In this single-model, personal-project, 50-pair study, the with arm used fewer tokens and less time on average, and the intervals exclude zero. Those are observations, not proof: H1 misses its preregistered bar and its power requirement, H2 misses its bar, and cache-read tokens dominate the total in both arms, so the result depends on how cached input is counted under the frozen rule. The with arm was used in only 22% of sessions that could have called recall, so the treatment as delivered differs from the treatment as designed; analysis follows assignment, so these results describe offering the tool, not using it. State-check calls did not fall, which does not support the mechanism the system was built on. Correctness could be worse with the tool and the study cannot rule that out. Plausible threats remain: schema overhead, stale-cache errors, scheduling contention, task selection, incomplete captures, scoring defects, and unverified model identity. Results hold for one model and one corpus and say nothing about other models, organizations, or workloads. The replay and cost families are unmeasured.

What would prove or refute H1: complete the archive sweep, reissue verification, and either collect the 73 pairs the power rule asked for (23 beyond the cap, which needs a recorded amendment) or accept that a target-sized claim is out of reach at the frozen design. H4 would need its own power analysis and a sample sized to it. H5 needs fault-injection runs. H6 failed outright and needs no further data to state. Null and adverse findings above are results.

## 8. Data availability and reproducibility

Raw run artifacts are committed under `benchmark/data/runs/` with a hash-chained index (`benchmark/data/index.jsonl`, 663 entries at last generation), expected-run ledger, and verdicts. Encrypted raw transcripts and second copies are only partly indexed: the archive reconcile (`benchmark/verification/k10/archive-reconcile-2026-12-15.json`) fails for 151 of 160 active runs, and no restore drill covers the confirmatory runs. Reproduction command, as rerun by the verifier: `python3.12 benchmark/harness/fleetbench.py score --root benchmark/data`, compared with `report/scored.json`; the independent re-derivation scripts are `benchmark/verification/k10/independent_rederive.py` and `independent_stats.py` (seed 3701215735). Figures and tables regenerate with `python3 paper/figures/make_figures.py <repo-root>`.

## 9. Cross-deliverable consistency and conclusion

This manuscript, `report/report.md`, and `docs/report/index.html` must show the same scored output and the same labels. At the time of writing, `report/report.md` and the HTML page still render the pre-collection PENDING shape and `scored.json` carries stale phase, registration, and verification fields; they disagree with this paper on whether results exist, and refreshing them belongs to the producer of those deliverables (issue #37 follow-up and the report deliverable). Until they are regenerated from the same scored output, none of the three is a final surface. Whatever they are updated to show, every unsupported effect stays UNPROVEN on all three.

Conclusion: the preregistered experiment was run to completion on 160 runs. Provisional, numerically reproduced results show a 13.7% token reduction and an 11.6% wall-clock reduction with intervals excluding zero, but the primary token claim is **UNPROVEN** (below its 20% bar, n 47, power requirement 73 against a cap of 50), correctness non-inferiority is **UNPROVEN**, adoption missed its target, and independent verification is **NOT CERTIFIED** on archive completeness. This is not a final claim; the final-claims gate (G3) is unmet.

## References

- [@fleet-prd] Muse. *Fleet MCP product requirements document*. Draft, 2026-11-22. [PRD.md](../PRD.md).
- [@fleet-plan] Muse. *Fleet MCP execution plan*. 2026-11-22. [Execution plan](../docs/execution-plan.md), especially Sections 3.1, 3.4, 3.5, and 8.
- [@fleet-skeleton] Muse. *Fleet MCP paper skeleton*. 2026-11-22. [Skeleton](skeleton.md). Structural source only; its affirmative claims are not adopted as results.
