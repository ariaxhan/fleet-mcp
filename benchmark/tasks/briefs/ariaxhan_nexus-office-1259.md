## Goal

Restore `com.aria.agentdb-requests-ingest` to a healthy receipt ok-rate. Chronic job-receipt failure trend escalated by `com.nexus.job-receipts-trend-loop` (closed-loop job receipts trend consolidation, `ariaxhan/nexus-office#503`).

- **Job:** `com.aria.agentdb-requests-ingest`
- **Trend slug:** `receipt-trend-agentdb-requests-ingest`
- **Threshold triggered:** `chronic-low-ok (11.7% < 95% over 60 >= 20 runs)` (stated policy: 7d effective ok-rate `< 95.0%` over `>= 20` runs, OR strictly rising failure rate across `2+` consecutive 7d periods `P2 -> P1 -> P0` with `>= 9` runs in `P0` and `>= 2` runs in `P1, P2`)
- **7d window (`P0`):** `7/60` effective ok (`11.7%`, `53` failed; rc distribution: `rc=1:53, rc=0:7, proof_fail:53`)
- **Period trend (`P2 -> P1 -> P0`):** `n/a` (`0/0`) -> `n/a` (`0/0`) -> `11.7%` (`7/60`) (`new-in-window (11.7% ok)`)
- **All-time receipts:** `7/60` effective ok (`11.7%`; all-time rc distribution: `rc=1:53, rc=0:7, proof_fail:53`)
- **Duration stats (`mean / p50 / p95 / max`):** `5.9s / 6s / 7s / 9s`
- **First / last receipt:** `2026-11-22T00:23:29Z` .. `2026-11-25T12:30:06Z`
- **Latest receipt status:** `FAILING (rc=1 at 2026-11-25T12:30:06Z)`

## Approach

Read the failing receipts and the job's log, find why runs exit nonzero or fail proof, and fix it in the code or config that owns the job (or retire the job if its code is gone).

## Acceptance

- [ ] every `com.aria.agentdb-requests-ingest` run in `receipts.jsonl` since the fix landed is ok (at least 5 consecutive), or the job is retired
- [ ] latest scheduled runs show `rc=0` and `proof_rc=0`

