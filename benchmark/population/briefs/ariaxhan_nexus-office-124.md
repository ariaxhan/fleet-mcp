Parent: #71. Prerequisite: none. Runs in parallel with the fixture step; owns no file it touches.

Deliver schema v2 and the v1 to v2 step in `migrate()`.

Owns: `nexus/ledger.py`.

Done:
- `SCHEMA_VERSION` is 2. `plans` gains `objective` and `autonomy`; `tasks` gains `objective`, `autonomy`, `parent_id`, `output`, `check`. Fresh files create exactly the seven tables with these columns.
- `migrate()` runs one step per version. The v1 to v2 step copies `objectives`, `observations`, `messages`, `gates` into `events` as kinds `objective`, `observation`, `radio.message`, `gate`; a delivered message also appends `radio.delivered` carrying the receiving flight and time.
- The step counts copied rows against source rows and drops the four legacy tables only when every count matches. A mismatch raises `LedgerError` and leaves the file at v1 with the existing backup beside it.
- Check: `python3 -m unittest tests.test_ledger` green; a fresh ledger reports user_version 2 and no legacy table in `sqlite_master`.
