# Confirmatory experiment status, issue #35

Observed 2026-11-23 (UTC). Status: NOT RUN, gate not met.
Readiness record, not an experimental result.

## Evidence

- `git ls-remote --tags origin` returns no tags: `bench-prereg-v1` is not frozen.
  No "with" run is permitted before it (AGENTS.md, preregistration rule).
- [Pilot status](pilot-status.md): pilot (#34) NOT RUN, so no paired-difference
  SD and no frozen confirmatory N exist. Issue #35's gate waits on that power computation.
- No `benchmark/` harness, task pool, or archive ledger on `origin/main`
  (only `benchmark/verification/`).
- Owner evidence ask `20261123T010940Z_b285f0` (Muse inbox, from #34) has no reply
  (`runner muse find b285f0`). No duplicate ask sent.

## Acceptance disposition

| Acceptance | Disposition |
|---|---|
| 60 to 100 runs at frozen N, complete capture | NOT RUN: no frozen protocol, N, harness, or task pool |
| Intent-to-treat analysis, adoption reported | NOT EVALUATED: no runs |
| Unpowered metrics reported UNPROVEN with required N | All metrics UNPROVEN; required N not computable without pilot variance |
| No stopping or expanding on observed significance | Held: zero confirmatory outcomes observed |

## Resume condition

Run only after `bench-prereg-v1` (tag, SHA-256, remote registration) and the
pilot's frozen confirmatory N exist. Then execute floor 30 x 2 arms up to the
frozen N (cap 50 x 2), ITT, no peeking. No invented protocol or task pool.

Scope boundary: personal-project corpus only. No TBS data, repos, issues, or MCP content.

## Frozen confirmatory N (2026-12-15 UTC)

- Source: `benchmark/analysis/pilot/power.json` (parallel_power.py, seed 20261123, 1000 trials x 10000 BCa resamples, n 30..100, 18 workers, 2842.7 s on the resume pass), input `token-log-ratios.json` sha256 d1862f31...d97d = `planning-input.json` pilot_input_sha256.
- Pilot: 10 pairs (R201-R220), pilot SD 0.4036, planning SD 0.4141 (max of all-pairs and excluding-R203), SD upper95 0.6813.
- required_n (80% BCa power, normal shape) = 73. Registered rule `selected_n = min(50, max(30, required))` (benchmark/harness/power.py:115) freezes confirmatory N = 50 pairs (the pool cap).
- Because 73 > 50, target_claim = UNPROVEN: the 50-pair confirmatory run is underpowered for H1 by this plan; proving it needs at least 73 pairs (a dated amendment enlarging the pool). Synthetic planning only, no "with" outcome.

## Confirmatory execution record (2026-12-15 UTC)

Status: EXECUTED. All 140 confirmatory runs (R221 to R360) have a terminal captured record under `benchmark/data/runs/`: 100 primary runs (50 tasks x 2 arms, the frozen N) plus 40 repeatability runs, per `benchmark/data/plan.json` (sha256 in `report/scored.json`). No stopping, expansion or exclusion on observed outcomes; run order and N followed the frozen plan. Retries and operator interruptions (all before any outcome was inspected) are in `benchmark/verification/confirmatory-deviation-R230-R232.md`.

Analysis is intent-to-treat, arms as assigned (`python3.12 benchmark/harness/fleetbench.py score`, output `report/scored.json`):

| Hypothesis | Result | Status |
|---|---|---|
| H1 total tokens | 47 scorable pairs: mean -13.7%, BCa 95% CI [-26.3%, -3.3%]; sensitivity with all 50 pairs: -13.2%, CI [-25.2%, -3.6%] | Bar (at least 20% reduction and CI excludes 0) NOT MET. Required N is 73 (pilot-planned), the cap is 50, so the preregistered effect is UNPROVEN at this N |
| H2 wall clock | -11.6%, CI [-19.8%, -2.6%], n 50 | 15% bar NOT MET |
| H3 state checks | +0.9%, exploratory | NOT MET |
| H4 correctness non-inferiority | difference -6.0 pp, CI [-33.3, 22.0] | UNPROVEN (needs a larger N) |
| H5 dead credential launches | no fault injection captured | UNPROVEN |
| H6 recall adoption (with arm) | 22%, CI [11.5%, 36.0%] | NOT MET (adoption reported as a result) |
| H7 sleep commands | 0 observed, upper 95% bound 5.8% | ZERO OBSERVED |

Not independently verified yet: no result is published; verification by a party other than the producer is still required.
