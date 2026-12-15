# Pilot complete, confirmatory N frozen

Dated registration: `benchmark/verification/registration/pilot-n-2026-12-15.json`.
Independent timestamp and verification: adjacent `pilot-n-2026-12-15.msg.txt`,
`.tsq` and `.tsr`. Numeric N is fixed before any confirmatory outcome.
This is a pilot planning record, not a claim of experimental effectiveness.

## Acceptance

- All 20 expected pilot assignments R201-R220 have terminal records, reconciled
  in `benchmark/verification/pilot/completed-runs.jsonl` and the expected ledger.
  R203 attempt-2 is preserved as a postlaunch outcome with server-log data loss
  and unverified v1 isolation explicitly recorded. It is never silently replaced.
- Harness isolation and capture repairs are in amendment v2 and issue #62.
  The minimal-terminal scorer defect is fixed by #64; rescoring all actual pilot
  records is exactly equivalent before and after that repair. Independent review
  and the complete passing test logs are in `benchmark/verification/pilot/`.
- Paired SD estimates below come from `benchmark/analysis/pilot/variance.json`.
  Raw input hashes and both original and refreshed scorer provenance are retained.
- Confirmatory N is **50 tasks, two arms per task**, frozen by
  the dated registration above. Uncapped first passing N: **73**.
  Planning status: **UNPROVEN**. This status is not a claim about
  the observed effect or correctness non-inferiority.
- Pilot data remains under `benchmark/analysis/pilot/`, never pooled with
  confirmatory data. No confirmatory or repeatability outcome was launched or
  observed before registration.

## Paired-difference SDs

| Metric and scale | All ten pairs | Excluding the R203 pair |
|---|---:|---:|
| Primary total tokens, log(with/without) | 0.4036146458592128 | 0.41411422121445185 |
| Wall time, log(with/without) | 0.23951966117002865 | 0.25329481738406073 |
| Binary correctness, with minus without | 0.4216370213557839 | 0.44095855184409843 |

These measured values cite `benchmark/analysis/pilot/variance.json`, with
independent reconstruction in
`benchmark/verification/pilot/resumed-independent-review.json`.
The registered amendment uses the larger raw token SD,
0.41411422121445185, and original ten-pair degrees of freedom (9).
Its one-sided 95% upper SD limit is 0.6812997122641681.
The nine-pair, eight-degree sensitivity is separately recorded, not substituted.

## Power and freeze

`benchmark/analysis/pilot/power.json` contains the full registered grid:
every integer N from 30 through 100, all three distribution scenarios,
1,000 synthetic samples per cell and 10,000 bootstrap resamples per sample,
seed 20261123. Those counts and the 80% target, two-sided alpha 0.05,
true ratio 0.80, floor 30 and cap 50 are preregistered design decisions.
Normal BCa improvement power at the cap is 0.638;
maximum Monte Carlo SE per cell is 0.015811388300841896.
The joint interval-plus-point decision is reported separately in that output.
No seed or simulation setting was rerun to cross a boundary.

Independent full-grid and selection checks:
`benchmark/verification/pilot/independent-n-freeze.json`.
The timestamp token proves the registration existed by its external timestamp.
Original `bench-prereg-v1` and amendment v2 bytes remain unchanged.
No effectiveness result is published here. Confirmatory claims require the
registered experiment and independent verification under G3.

## Harness and execution findings

| Finding | Repair and retained evidence |
|---|---|
| R203 v1 attempted unrelated startup and discarded server logs | #62, dated amendment v2, effective-surface prelaunch proof, all original evidence retained and data loss declared |
| Untracked outcomes and verifier exceptions could escape capture | #62, complete outcome and terminal capture plus regression tests |
| Minimal terminal records were not explicitly unscorable | #64, explicit data-loss handling; actual pilot scorer equivalence independently verified |
| Runner timeout removed the planner cwd and stdout consumer | Durable per-N checkpoints reused with unchanged input key; resumed stdout and final output use persistent archive paths; orphan recovery receipt retained |
| Main scorer changed after initial variance provenance | Original receipts preserved; refreshed provenance independently checked with identical numerical inputs |

Full pilot archive audit: `benchmark/verification/pilot/archive-final.json`.
Live checks of all destinations this attempt:
`benchmark/verification/pilot/resumed-independent-review.json`.
Final analysis and registration archive checks:
`benchmark/verification/pilot/final-analysis-archive.json`.
The R203 data-loss incident remains visible despite successful archive copies.

Historical readiness and resume records follow. They are provenance, not current
waits or descriptions of the completed pilot.

# Pilot resume audit, issue #34

Observed 2026-12-15 UTC at `aaf86d3ef49f7bc01b66046952ed6e04e94ab3ea`.
This audit reports readiness, not experimental effects. No arm ran in this attempt.

- Issue #62 is closed and its isolation/capture amendment is on main. The
  original preregistration and R203 attempt-2 remain unchanged.
- `git ls-remote --tags origin 'bench-prereg*'` returns only v1 (annotated
  `b7fe4ba6e670f3304e923841c9ff826fa20a7cd2`, peeled
  `de040a1938d1040a07aa15f66ce880d89375721f`). Remote v2 is absent.
  The registration README requires that tag on origin before any with run.
- Dispatched [#63](https://github.com/ariaxhan/fleet-mcp/issues/63) with the
  exact frozen commit, digest message and remote verification command. It owns
  trusted publication of the existing registration tag, not a new experiment.
  This lane is instructed never to push. Do not bypass registration with a
  local tag or alter the frozen amendment.
- `build_prereg.py --check` and `build_amendment.py --check` pass. Homebrew
  OpenSSL 3 verifies the existing v2 RFC 3161 token: `Verification: OK`.
- Recovered the archive receipt from prior unlanded commit `0fb3dec` without
  replacing the R203 evidence already landed in `2080357`. Independently
  rehashed all 20 receipt entries against the existing archive objects:
  every checksum matches. Destination acknowledgements are historical receipts,
  not a new remote-copy audit. R203 server-log data loss remains recorded.
- Only one pilot terminal record exists: R203 attempt-2. The next seeded
  assignment is R204, then R205. Nineteen assignments remain. Pilot SD and
  confirmatory N remain UNPROVEN. No confirmatory outcome was launched.
- Local shadow trial is ineligible: pilot execution requires authenticated
  model-provider calls and live capture, rather than an isolated credential-free
  failing implementation test. No shadow output was applied or graded.
- Fleet recall failed with `freshness_unmet`; CLI fallback returned `No DB`.
  No stale recall was substituted. Prior attempt log and artifacts were read.

Independent review of the final amended harness approves prelaunch readiness;
all 66 benchmark regression tests passed. The review found that the minimal
terminal fallback record cannot be scored (`KeyError: wall_s`). Dispatched
[#64](https://github.com/ariaxhan/fleet-mcp/issues/64) for explicit unscorable
failure handling before analysis. No missing measurement may be reconstructed.

`npm test` initially failed one snapshot-count assertion (2 observed, 3
expected, `tests/read-paths.test.ts:37`). The full retry with `TMPDIR=/tmp`
passed, including migrations and archive tests. The first failure is retained
in `benchmark/verification/pilot/resume-audit-2026-12-15.json`.

The prior checkpoint below is historical. Its wait on #62 is superseded by #63.

# Pilot execution checkpoint, issue #34

Observed 2026-12-15 UTC at source `c4e2fe8217b9b020f816028a221e5a4da85bd5c1`.
The historical readiness record below is retained. Its missing-prerequisite
statements no longer describe the current repository.

## Current execution

- `bench-prereg-v1` resolves remotely to annotated tag
  `b7fe4ba6e670f3304e923841c9ff826fa20a7cd2`, targeting
  `de040a1938d1040a07aa15f66ce880d89375721f`. The JSON hash matches the
  registration record. OpenSSL 3 verifies the RFC 3161 token successfully.
- `build_prereg.py --check` and `freeze_plan.py --check` reproduce the frozen
  inputs. The fresh task audit finds all 60 executable inputs ready
  (`benchmark/verification/pilot/readiness.json`).
- Only R203, the first scheduled pilot run, has launched. Attempt 1 stopped
  before launch because Wrangler was missing. `npm ci` fixed that setup fault;
  independent review allowed attempt 2. Both attempt identities are preserved.
- Attempt 2 completed. It remains a postlaunch outcome, never a permitted
  retry. Raw events and stderr are encrypted in the existing append-only
  archive; the record, diff, reset and corpus receipts are retained there too.
  This checkpoint publishes no experimental effect or correctness claim.
- The run exposed an unrelated Canva MCP startup connection attempt despite
  `--ignore-user-config`. Authentication failed. Successful external access or
  tool use is not established, and effective schema overhead is unverified.
  Reading a host workflow skill alone does not prove contamination.
- The harness discarded server stdout/stderr. This is a recorded data-loss
  incident, not a reconstructed empty log. Independent review also identified
  risks around untracked outcome capture and verifier exceptions. No
  untracked-file loss was demonstrated for R203.

## Resume contract

Waits on [ariaxhan/fleet-mcp#62](https://github.com/ariaxhan/fleet-mcp/issues/62),
which owns the bounded isolation/capture repair, independent verification and
new dated registration amendment. Its full brief includes the observed error,
owned mechanisms, regression tests, effective surface checks and preservation
requirements. No further arm is launched before that amendment. Preserve
`bench-prereg-v1`, R203 and all original evidence. Do not silently rerun,
substitute or exclude this postlaunch outcome.

Nineteen pilot assignments remain unlaunched. Pilot SD and confirmatory N are
UNPROVEN pending complete usable pilot evidence under the amended protocol.
No confirmatory outcome was launched or observed. Pilot evidence remains
separate, never pooled into confirmatory analysis. The issue remains open.

## Validation and continuation evidence

- `npm test` passed (Worker tests, migrations and archive tests).
- `python3.12 -m unittest tests/bench_harness_test.py tests/bench_freeze_inputs_test.py`
  passed. Existing ResourceWarnings are retained in the attempt transcript.
- The real local Worker reset/surface proof passed:
  `benchmark/verification/pilot/cold-reset-proof.json`. The original frozen
  proof was restored byte for byte rather than overwritten.
- `benchmark/verification/pilot/R203-prelaunch.json` and
  `R203-deviation.json` record independent adjudication and raw artifact hashes.
- The previous attempt directory contains an empty `agent.log`, no checkpoint
  and no checkout. This attempt found no prior run directory and did not redo
  a previous benchmark effect.
- Fleet recall returned `freshness_unmet`; the AgentDB fallback initially
  found no database. The failure was not bypassed with stale recall.
- Local-model shadow collection was ineligible: this task executes authenticated
  model runs and live capture, rather than a credential-free isolated failing
  implementation test. No local shadow was enqueued or graded.

Scope boundary: personal-project corpus only. No excluded corpus was accessed.

## Historical readiness record

# Pilot status, issue #34

Observed at 2026-11-23T01:09:40Z. Status: NOT RUN, prerequisites absent.
This is a readiness record, not an experimental result or a preregistration.

## Evidence

- Inspected canonical `main` at `1f11d37`, in sync with `origin/main`
  (`vaults ctx`). `git ls-tree -r --name-only origin/main` contains no
  `benchmark/` tree, harness, task pool, metrics contract, or archive ledger.
- `git tag -l` and `git ls-remote --tags origin bench-prereg-v1` returned no
  registration tag. No frozen protocol was available to execute.
- [Issue #33](https://github.com/ariaxhan/fleet-mcp/issues/33) was OPEN with
  its acceptance unchecked (`gh issue view 33 --repo ariaxhan/fleet-mcp
  --json state,body`). Its gate requires G2, task pool, harness, and archive.
- [README](../README.md#status-revision-first) identifies revision as the
  current phase. [Scored state](../report/scored.json) records G0 not passed,
  `preregistration.frozen=false`, and pending registration and verification.

## Acceptance disposition

The planned pilot size is 10 tasks with two arms, per
[execution plan Section 8.1](execution-plan.md#81-design-summary-of-revised-prd-section-8).
No arm was launched in this attempt. No run artifact was generated or lost.
Absent prerequisites are not reconstructed evidence or data-loss runs.

| Issue acceptance | Disposition |
|---|---|
| Execute pilot with complete capture | NOT RUN: no frozen protocol, harness, task pool, or archive |
| Validate harness and record fixes | NOT EVALUATED: harness absent |
| Estimate paired-difference SD | UNPROVEN: no captured pilot pairs |
| Compute and freeze confirmatory N | UNPROVEN: no pilot variance or frozen analysis contract |
| Keep pilot separate | No pooling performed; future execution must preserve separate phase identifiers |

## Resume condition

Execute only after the owning chat supplies the committed protocol and
`bench-prereg-v1` tag, SHA-256, remote timestamped registration, and prerequisite
gate evidence. Check those against the actual task snapshots, exact model and
CLI identity, arm order, cache assignments, capture infrastructure, and harness
command before launching. Follow the frozen power calculation, record any
design fixes as dated amendments, and freeze confirmatory N before observing
confirmatory outcomes. Do not substitute an invented task pool or protocol.

Owner-held evidence was requested through Muse inbox message
`20261123T010940Z_b285f0` from `runner:ariaxhan/fleet-mcp#34`. The request asks
only for registration evidence held in the owner chat or Muse-side state.
It does not delegate runner execution. Independently verify any reply before
acknowledging it. Issue #34 remains open for runner verification.

Scope boundary: personal-project corpus only. No TBS data, repos, issues, or
MCP content may be read, ingested, quoted, or served.
