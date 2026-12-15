Aria's standing rule (2026-10-21): no collection without a closed loop. Lane reports are the fleet's richest record of what actually works — and nothing reads them as a set.

Collection: ~/cm-studio-lanes/*-report.md — 96 reports and growing (plus the lane logs beside them). Checkpoint discipline writes them; each is read once, by its own lane's supervisor, at delivery. Cross-lane patterns are never extracted: which seats fail in which ways, which brief shapes produce clean landings vs stalls, duration distributions per work class, recurring blocker classes. The #486 brief scorecard did this once, by hand, and changed the brief schema — that extraction is a loop, not an event.

Build the loop:
- A registry job (weekly) that consolidates lane reports into: per-seat outcome rates (landed / blocked / died), blocker classes ranked, brief-defect classes (missing fields that predicted trouble), duration stats per work class.
- Output: dated report under _meta/reports/ + the improvement channel that already exists: brief-schema and lane-protocol change proposals filed as issues when a class crosses threshold — consumed by the brief machinery, not just read.
- BACKFILL: the first run processes all 96 existing reports.
Completion surface: the new job's scheduled receipts (rc=0, two consecutive runs) + the backfill report with the current seat/blocker tables.
Program record: ~/workspace/nexus-office/closed-loop-program/INVENTORY.md.