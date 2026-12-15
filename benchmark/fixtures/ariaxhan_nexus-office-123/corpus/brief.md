Parent: #71. Prerequisite: none. Runs in parallel with the schema step; owns no file it touches.

Deliver one builder that produces a v1 ledger shaped like the live file.

Owns: `tests/ledger_fixture.py`.

Done:
- `build(path)` creates user_version 1 with the seven engine tables plus `objectives`, `observations`, `messages`, `gates` using the exact live DDL.
- It seeds one row per legacy table, one delivered and one undelivered message, and one plan, task, and flight.
- Check: opening the built file with sqlite3 lists eleven tables and one row in each legacy table.
