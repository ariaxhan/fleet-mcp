Parent: #71. Prerequisites: #123 and #124. Serial: integrates both.

Deliver the parity test.

Owns: `tests/test_ledger.py`.

Done:
- Upgrading the #123 fixture through `Ledger()` yields a `sqlite_master` (tables, columns, indexes, triggers) equal to a fresh v2 file.
- Event rows of kinds `objective`, `observation`, `radio.message`, `gate` equal the seeded legacy row counts, and the delivered message has one `radio.delivered` event.
- `ledger.sqlite.bak-1` exists beside the upgraded file and still opens at user_version 1.
- `integrity_check()` on the upgraded file returns an empty list.
- Check: `python3 -m unittest tests.test_ledger` green.
