# Measurement schema (benchmark/metrics.md)

Defines every reported metric. Companion to PRD Section 8 and 11.2. Scope: Codex solo on the pinned model
(pre-freeze selection `gpt-6.1-sol`, reasoning `low`, `codex-cli 0.163.0`, recorded in docs/prereg-status.md; the
frozen values live in `bench-prereg-v1`). Personal-project corpus only. Design-decision numbers are labeled as such.

Every number in `report/scored.json` is produced by one command and nothing else:

```
python3 benchmark/harness/fleetbench.py score --root benchmark/data
python3 benchmark/harness/fleetbench.py score --root benchmark/data --check   # fails if scored.json differs
```

The scorer re-parses archived raw event streams (`runs/<run>/attempt-N/events.jsonl`); the harness's own derived
fields in `record.json` are cross-checked and any mismatch is listed under `integrity.token_mismatches`.

## Raw data layout (`benchmark/data/`)

| Path | Content | Written by |
|---|---|---|
| `plan.json` | seed, per-task arm order, blocks, repeat runs, run IDs, plan SHA-256 | `fleetbench.py plan` |
| `runs/<run_id>/attempt-N/events.jsonl` | raw `codex exec --json` stream | harness `run` |
| `runs/<run_id>/attempt-N/record.json` | model, CLI, prompt hash, timestamps, price record, cache receipt, start-state hashes, thread ID | harness `run` |
| `runs/<run_id>/attempt-N/cache-reset-receipt.json` | cache condition and emptiness receipt | harness `run` |
| `runs/<run_id>/attempt-N/final.diff` | artifact for the verifier | harness `run` |
| `verdicts/<run_id>-aN.json` | independent correctness verdict, keyed by run ID only (arm hidden) | verifier |
| `server-cost/<window>.json` | `{window_id, cost_usd, source, run_ids}` platform cost over a window | `scripts/platform-cost.mjs` output |
| `faults/*.json` | `{opportunities, launches_with_dead_credential, condition}` fault-injection receipts | fault-injection run |

Run IDs are opaque (hash of seed, task, arm, repeat). The arm mapping lives in `plan.json`; verdict files carry the
run ID only, so correctness scoring is blind to arm where the verifier is deterministic or run before unblinding.

## Harness guarantees (acceptance for contamination)

- Arms: each task has one `with` and one `without` run, order drawn from `Random(seed|order|task)`; blocks of `block_size` tasks; sequence within block drawn from `Random(seed|block|b)`. Re-derived by the plan test.
- Fresh agent: one new `codex exec --ephemeral` process per attempt; no resume or fork. The scorer fails integrity if any `thread_id` repeats across runs.
- Isolated worktree: `git worktree add --detach` at the task's frozen start commit into a path that must not exist; removed after capture. Scorer fails integrity if a worktree path is shared by two runs.
- Fixtures and memory: fixtures copied fresh; the agentdb snapshot is copied fresh and its tree hash must equal the frozen hash or the run aborts before launch. Per-task start-state hashes (tree HEAD, memory, fixtures) must be identical across a task's runs, else `integrity.start_state_identical_per_task` lists the task.
- Cache reset: before every `with` run the reset command empties KV, verification and render stores in the run namespace and prints their counts; any non-zero count aborts the run before launch (a harness fault, not an outcome). The receipt is archived. `without` runs record `applicable: false`. Warm-cache runs would be a separate descriptive factor and are never pooled; the scorer lists any `with` run lacking a cold receipt.
- Ordering rule: a `with` run is refused unless git tag `bench-prereg-v1` exists. `--selftest` stamps records `selftest: true`; the scorer excludes them and refuses to write them into `report/scored.json`.

## Token accounting (M1)

Provider fields (Codex `turn.completed.usage`): `input_tokens` I (inclusive of cached input), `cached_input_tokens` R,
`cache_write_input_tokens` W (0 when absent), `output_tokens` O (inclusive of reasoning), `reasoning_output_tokens`.
Normalization: U = I - R - W; T = U + R + W + O = I + O. Reasoning output is a subset of O and is never added again.
Confirmed for the pinned model against `docs/spike/evidence/token-calibration.jsonl` (I 20137, R 12288, O 10, T 20147,
rollout `total_tokens` 20147) by `fleetbench.py confirm-tokens`; the receipt is `benchmark/verification/token-capture-receipt.json`.
If any required field is absent or R + W exceeds I, the run's tokens are missing (never zero-filled).

## Metric definitions

Common conventions. A run is one task-arm observation; a task's value sums its attempts. "Pair" means the task's
first (repeat index 0) `with` and `without` runs in the cohort. Cohorts (pilot, confirmatory, repeatability) are scored
separately and never pooled; only the confirmatory cohort fills the H outcomes.

| ID | Metric | Unit | Denominator | Capture source | Aggregation | Missing-data rule | Interval method |
|---|---|---|---|---|---|---|---|
| M1 | Total tokens per task (primary, H1): T summed over attempts | tokens | one per task-arm | `turn.completed.usage` in events.jsonl | Per task T; estimand mu = mean of ln(T_with/T_without) over pairs; report 100*(exp(mu)-1) and reduction 100*(1-exp(mu)) (geometric mean ratio) | Failed tasks keep their positive totals (failure-stratified table is a sensitivity analysis). A missing or zero total excludes that pair from the estimate, lists it in `excluded_pairs`, and the H1 status becomes UNPROVEN. Zero is never log-transformed | Task-pair BCa bootstrap, 95%, 10,000 resamples, frozen seed (design decisions); paired t on the log ratios as robustness. Success bar: point reduction at least 20% AND BCa interval excludes 0 |
| M1a | Token components U, R, W, O, reasoning O | tokens | per task-arm | same | Arithmetic mean per arm, reported separately beside M1 | Component missing means T missing | None (descriptive) |
| M1b | Tool schema and descriptor overhead (with arm) | tokens | per with-run | First-turn input of the with run minus first-turn input of the paired without run, from the per-turn usage in the stream | Mean over pairs, reported separately, never subtracted from M1 | Needs per-turn usage; if only one `turn.completed` exists it is reported as not separable, not guessed | None (descriptive) |
| M2 | Model cost per task | USD | per task-arm | Tokens from M1 and the price record copied into record.json at run time (`benchmark/prices/README.md`): (U*p_in + R*p_cache + W*p_write + O*p_out)/1e6, summed over attempts | Mean per arm; paired ln ratio as M1 when all prices present | A run without a price record or with missing tokens has cost missing, counted in `runs_missing_cost`, never zero. Codex rollouts have no cost field | Same BCa as M1 on paired ln ratios |
| M3 | Allocated server cost per task (with arm) | USD | per with-run | `server-cost/<window>.json` platform cost over the run window | cost_window * (run's server tool calls / sum of server tool calls of the window's runs) | A window with zero server calls is listed under `_unallocated_windows`; cost is never split evenly to fill a gap. Control arm is n/a | None; allocation rule is deterministic |
| M4 | Wall-clock time per task (H2, key secondary) | seconds | one per task-arm | Harness monotonic clock around the agent process, summed over attempts (includes timeouts; verification time is outside this clock and reported separately when present) | Paired ln ratio as M1; speed improvement 100*(t_ctrl - t_with)/t_ctrl | A timed-out run keeps the timeout as its wall time. A zero control time is undefined: the pair stays in the ledger and is excluded from the ln ratio with absolute seconds reported | Paired t two-sided on ln ratios (confirmatory test), t interval reported; Holm with M9 |
| M4a | Tool time (subset of M4) | seconds | per task-arm | Per-item durations when the stream carries them | Mean per arm | Not captured by the pinned CLI stream version unless item timestamps exist: reported missing, not estimated | None |
| M5 | Tool calls: total, by type (command, mcp), by class | calls | per task-arm | `item.completed` items of type `command_execution` and `mcp_tool_call` | Total authoritative; classes (state_check, read, verification, render, recall, sleep, refetch, mcp_server) are not disjoint and may exceed the total | Run without a parsable stream: calls missing | None for counts |
| M6 | State-check and re-fetch calls per task (H3, exploratory) | calls | per task-arm | Classifier in `capture.py`: state_check commands (gh issue/pr view/list/checks, sqlite3, vaults ctx, gh api, git status, wrangler deployments), server state-check tools, and repeats of an identical read or state command (refetch) | Mean per arm; pct change = 100*(mean_with - mean_ctrl)/mean_ctrl; bar at most -50% | Pair missing a stream is dropped from H3 only and listed | BCa on paired differences, 10,000 resamples |
| M7 | Sleep commands (H7) | commands | with-arm runs | class `sleep` (regex `sleep <digits>`) | Total and runs-with-sleep | Missing stream: run not counted, listed | If zero of n runs: one-sided 95% upper bound 1 - 0.05^(1/n); n = 0 uninformative |
| M8 | Recall adoption (H6) | proportion | with-arm runs | At least one `recall_*` MCP call or `agentdb recall` command | runs with recall / with runs; bar at least 0.80 | Missing stream: run excluded from numerator and denominator, listed | Clopper-Pearson exact 95% |
| M9 | Correctness (H4, key secondary) | binary | all assigned task-arm observations | `verdicts/<run_id>-aN.json` from the frozen deterministic verifier or rubric, final attempt | Paired cells (with only, control only, both, neither); Delta = P(with) - P(control) | Incomplete, timed out, or unverified scores false; never dropped | Exact unconditional paired-binomial non-inferiority, margin -5 points, tail alpha 0.025, nuisance grid 400 points (design decision), Holm with M4. Likely UNPROVEN at N 30 to 50 |
| M10 | Dead-credential launches (H5) | launches | fault-injection opportunities | `faults/*.json` receipts (expired, missing, unknown, mid-run-expiring) | events / opportunities | An uncaptured condition is a missing receipt, not zero | Zero events: 1 - 0.05^(1/n); otherwise exact binomial; clustered by task, dependence disclosed |
| M11 | Reliability: S, A, C, F, R, E | tasks, attempts | S (started) per endpoint table in PRD 11.2 | attempt records and verdicts | F/S first-attempt success, C/S eventual success, R/S needing another attempt, E/A extra-attempt fraction, A/C attempts per completed task | Zero denominator: undefined with numerator and denominator shown, never zero. Assigned-but-never-started reported separately | Exact binomial 95% per proportion |
| M12 | Errors: failed commands and failed MCP calls | calls, tasks | call-level: failed / eligible calls; task-level: tasks with at least one / tasks started | `exit_code` and `status` on items | Both reported separately, never mixed | Missing stream: unknown, listed | Exact binomial 95% |
| M13 | Cache behavior (with arm) | hits, misses, bytes | per with-run, per tool | Server response cache metadata and the run's origin run ID; cold-reset receipt | Hit rate = hits / (hits + misses); an unexplained cross-run hit is a protocol deviation | Absent metadata: missing, not zero | None (descriptive) |
| M14 | Attempts and timeouts | attempts | per task-arm | number of `attempt-N` directories; `timed_out` | sum, mean per arm | Missing attempt directory is data loss, reported | None |

## Missing data and failures (all metrics)

Assigned tasks stay in the ledger. A run whose raw data is missing is listed under `cohorts.<c>.missing`, excluded
from estimates that need it, and no result is claimed from it: the affected outcome status becomes UNPROVEN with the
pairs named. Aborts, timeouts, credential failures and worker deaths are outcomes (correct = false, tokens consumed
so far kept), not exclusions. Harness faults defined in advance (cache not cold, snapshot hash mismatch) abort before
launch, create no run record, and are re-run under the same run ID in a new attempt directory only after the cause
is logged. Intent-to-treat: assignment is preserved including tool non-adoption.

## Reporting

`report/scored.json` carries, per outcome, control, treatment, absolute difference, percent change, interval, N and
status, plus `inputs_sha256` (hash of every raw file read) so a verifier can confirm the inputs. Statuses are MET,
NOT MET (null result), or UNPROVEN with what would prove it. Nothing is rounded up; values are rounded to three
decimals at write time only.

## Scorer coverage

Implemented and recomputed by `score`: M1, M1a, M2, M3, M4, M5, M6, M7, M8, M9, M10, M11, M12, M14.
Defined but not yet emitted: M1b (needs per-turn usage across paired runs), M4a (needs item durations in the CLI
stream), M13 (needs server cache metadata per run). Until the experiment supplies those captures the scorer reports
nothing for them and no document may cite a value. Repeatability mixed-model decomposition (PRD 8.4) is analysis
frozen at preregistration and added to the scorer then; until it exists the within-task-arm variance is not reported.

## Observed capture hazards (2026-12-13 live check)

A live `codex exec --json` call on `gpt-6.1-sol` returned its message but never emitted `turn.completed` within
10 minutes while the host was loaded and the user config started many MCP servers. The harness therefore (a) runs
the agent under the task timeout, (b) marks a run with no `turn.completed` as `ready_for_scoring: false` with tokens
missing (M1 missing-data rule, never zero), and (c) passes `--ignore-user-config` so only the arm's own MCP servers
load. The token-field confirmation rests on the archived evidence `token-calibration.jsonl` plus its rollout metadata
(receipt `benchmark/verification/token-capture-receipt.json`), where `turn.completed.usage` was present.
