## Problem
`_meta/agentdb/agent.db` (+ `-wal`/`-shm`) and `_meta/.session_id` were tracked. The binary `.db` can't merge, so every-session churn produced recurring "divergent branches, can't push" pain (e.g. 2026-06-06 dual-checkpoint: local `3a426ef` vs origin `b2d7bca`, identical trees, diverged hashes).

## Fix
- kernel plugin: `agentdb export-json` (deterministic text snapshot, FTS rebuilt on import) + `agentdb import-json` (rehydrate). Wired into `write-end` (refresh) and `cmd_init` (auto-rehydrate clones).
- our4cuts: gitignore + untrack raw `.db`/`-wal`/`-shm`/`.session_id`; commit `agent.db.json` instead.

## Verify
- Round-trip: export → import → 11/11 tables exact, FTS recall returns hits. ✓ (proven locally)
- Deterministic: two exports byte-identical. ✓