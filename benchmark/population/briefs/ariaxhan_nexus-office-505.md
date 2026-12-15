Aria's standing rule (2026-10-21): no collection without a closed loop — scheduled consolidation, extraction, pattern matching, a learning output something consumes.

Collection: the Tower flight ledger (~/Library/Application Support/nexus/ledger.sqlite, 1.8 GB — plans, tasks, flights, artifacts, landings, events). The Tower consumes it operationally. Its OUTCOME patterns are extracted only by one-off manual audits: the 2026-10-20 circling audit (596 issues scanned by hand) found held-flight classes, baseline poisoning, and believed-done-but-isnt items that a standing loop would have surfaced as routine output.

Build the loop:
- A registry job (weekly) that consolidates flight outcomes from the ledger: hold reasons ranked, check-failure classes (own work vs baseline), landing latency distribution, cancellation classes, flights held beyond their estimate.
- Output: dated report under _meta/reports/ + any NEW recurring class (same hold/failure class above threshold in consecutive periods) routes to the fix pipeline as an issue — the circling-audit findings become a standing extraction, not an annual event.
- Read-only against the live ledger (WAL/snapshot discipline); the job never writes the ledger.
- BACKFILL: the first run consolidates the full existing history.
Completion surface: the new job's scheduled receipts (rc=0, two consecutive runs) + the backfill report naming the current top classes with counts.
Program record: ~/workspace/nexus-office/closed-loop-program/INVENTORY.md.