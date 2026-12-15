**Owner:** Studio coordinator lane.
**Stall window:** no receipt in D1 within 15 minutes of the test schedule's first cron fire = stalled; report on this issue.
**Completion surface:** D1 rows in `shadow_receipts` + R2 objects under the `shadow/` prefix (fleet-schedules shadow resources), read back AFTER the test Workflow instance is terminated mid-run. The run's record must survive its executor.

## The ask
Aria (2026-10-14 16:28 PDT): if the Studio goes down, can Cloudflare hold the schedule? This issue is the FIRST SHADOW TEST of Item (a) only — zero production change, zero live sends, no cutover.

## Design of record
`cloudflare-item-a-design-2026-10-10.md` + `cloudflare-program-plan-2026-10-10.md` (goal workspace `ai-systems-that-work-unattended`). Scope per §2: briefings/dispatch class only. Pricing re-verified 2026-10-14 against Cloudflare's official pages — the design's figures hold.

## Test plan
1. Standalone `fleet-schedules` repo (§9.1: GitHub is the source of truth; the Studio checkout is replica #2). `schedules.json` is the platform-neutral schedule record; the Wrangler config is kept in the repo. No dashboard hand-edits — the repo is the schedule. Workflow `default_retention` set explicitly in config (§10) — never the platform default.
2. Scheduler Worker: one Cron Trigger per schedule → a per-schedule Workflow (§10 cron-concurrency note). The Workflow's FIRST step writes the run's receipt — D1 row in `shadow_receipts` (schedule_id, instance_id, fired_at, source=cron) + R2 object under `shadow/receipts/` — before any work. Work product goes to shadow sinks only (R2 `shadow/` + D1), never delivered.
3. Schedules in this test: ONE dedicated test schedule (fast cron, proof only) + the briefing class in shadow: morning-briefing, midday-pulse, research-digest, evening-reflection.
4. PROOF: the test schedule fires from Cloudflare's own Cron Trigger with every Mac host out of the loop. Once the receipt lands, the Workflow instance is terminated mid-run (after the receipt step). The receipt is then read back from BOTH D1 and R2.

## First-cycle report (against §4 parity criteria)
- fired within its window?
- receipt written at creation?
- output produced and non-empty? (on a completed shadow run)
- content class matches the class definition? (byte-equality NOT required)

Full parity (≥6 consecutive cycles × ≥3 schedules, zero missed fires, zero missing receipts) is a LATER phase — it is NOT started by this issue, and cutover is not this issue's call.

## Exit notes (§5)
- Schedules as code: `schedules.json` is platform-neutral; Cron Triggers are a convenience — any external cron can POST the same Workflow-start endpoint (~1h to re-point).
- Workflows: step logic is plain JS; re-implementation on another runner (Temporal/Inngest/self-hosted) is bounded — days, not weeks.
- D1: SQLite — exportable to plain SQL via `wrangler d1 export` at any time. R2: S3-compatible; receipts are small JSON, bulk-exportable. Neither is a lock for this data class.
