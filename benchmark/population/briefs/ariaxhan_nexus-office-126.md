Parent: #71. Prerequisite: #125. Serial: touches the running tower.

Deliver the controlled live v2-to-v3 repair and its record. This closes #71.

Owns: installed Nexus checkout/runtime and `docs/NEXT.md`.

## Done

- [ ] Record pre-change `user_version`, table/column/foreign-key shape, and row counts from a read-only SQLite backup. Preserve the existing `ledger.sqlite.bak-1` byte-for-byte.
- [ ] Prove the exact merged #125 build against a disposable copy first: v2-to-v3 removes stale `objective_id` references to the dropped `objectives` table, preserves all rows/replacement fields/events, and permits a rolled-back task insert with foreign keys enabled.
- [ ] With the tower paused, update the installed Nexus checkout to the exact reviewed #125 merge commit and restart `com.nexus.tower`; do not run migration from a review worktree.
- [ ] First controlled open creates `ledger.sqlite.bak-2`, reports `user_version=3`, retains the seven v2 application tables, and leaves no `objective_id` column or foreign key targeting `objectives`.
- [ ] Plans, tasks, flights, landings, and artifacts equal their recorded pre-change counts. Events equal the pre-change count plus only deterministic missing-state backfills and one `ledger.migrated` event; record the exact delta by kind.
- [ ] `PRAGMA integrity_check`, `PRAGMA foreign_key_check`, and `Ledger.integrity_check()` are clean. `python3 -m nexus status` works from the installed checkout and a new disposable task can be admitted without `no such table: main.objectives`.
- [ ] Resume the tower only after those checks pass. Confirm one normal probe flight launches and lands under the v3 process.
- [ ] `docs/NEXT.md` records exact commit, versions, before/after counts, both backup paths/hashes, integrity results, event delta, tower PID/start time, and the post-resume flight id.

The live ledger was prematurely moved from v1 to PR129-style v2 by cancelled flight `flt_88142dd1ded2` at 2026-09-04T08:28:45Z. Read-only audit found zero legacy objective rows and zero non-null objective links, so no relationship values were lost; the remaining defect is the stale v2 foreign-key shape. Do not restore the v1 backup over newer flight history.
