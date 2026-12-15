Owner: Nexus Office chat.

## Goal

Restore `com.aria.distillations` to a healthy receipt ok-rate. Chronic job-receipt failure trend escalated by `com.nexus.job-receipts-trend-loop` (closed-loop job receipts trend consolidation, `ariaxhan/nexus-office#503`).

- **Job:** `com.aria.distillations`
- **Trend slug:** `receipt-trend-distillations`
- **Threshold triggered:** `rising-failure-trend-2p (P2 -> P1 -> P0)` (stated policy: 7d effective ok-rate `< 95.0%` over `>= 20` runs, OR strictly rising failure rate across `2+` consecutive 7d periods `P2 -> P1 -> P0` with `>= 9` runs in `P0` and `>= 2` runs in `P1, P2`)
- **7d window (`P0`):** `11/13` effective ok (`84.6%`, `2` failed; rc distribution: `rc=0:11, rc=75:1, rc=124:1`)
- **Period trend (`P2 -> P1 -> P0`):** `73.3%` (`11/15`) -> `100.0%` (`14/14`) -> `84.6%` (`11/13`) (`rising-failure-2p (-15.4 pp ok vs P1)`)
- **All-time receipts:** `130/147` effective ok (`88.4%`; all-time rc distribution: `rc=0:131, rc=1:10, rc=124:3, rc=70:1, rc=75:1, rc=78:1`)
- **Duration stats (`mean / p50 / p95 / max`):** `303.9s / 105s / 360s / 14062s`
- **First / last receipt:** `2026-09-27T01:00:05Z` .. `2026-12-10T02:00:05Z`
- **Latest receipt status:** `FAILING (rc=124 at 2026-12-10T02:00:05Z)`

## Approach

Read the failing receipts and the job's log, find why runs exit nonzero or fail proof, and fix it in the code or config that owns the job (or retire the job if its code is gone).

## Acceptance

- [ ] every `com.aria.distillations` run in `receipts.jsonl` since the fix landed is ok (at least 5 consecutive), or the job is retired
- [ ] latest scheduled runs show `rc=0` and `proof_rc=0`

### Do what
Find why com.aria.distillations runs exit nonzero (rc=124 timeout, rc=75) and fix the owning code or config, or retire the job if its code is gone.

### Done when
At least 5 consecutive com.aria.distillations receipts since the fix are ok with rc=0 and proof_rc=0, or the job is retired.

### Who can do it
lane

### Needs GUI session
no - job logs, receipts and source only

### Deadline
2026-12-13T17:00:00-08:00

