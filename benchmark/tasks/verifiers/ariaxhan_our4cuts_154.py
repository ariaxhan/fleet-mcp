#!/usr/bin/env python3
"""Oracle for our4cuts#154: client 'soccer2' exists as a venue (not an event) with public_board=0
and consent_required=0. Applies every migrations/*.sql in order to an in-memory SQLite and inspects
the resulting venues row. Offline, stdlib only."""
import sqlite3, sys
from pathlib import Path

files = sorted(Path('migrations').glob('*.sql'))
if not files:
    print('FAIL: no migrations'); sys.exit(1)
db = sqlite3.connect(':memory:')
db.row_factory = sqlite3.Row
for f in files:
    try:
        db.executescript(f.read_text())
    except Exception as e:
        print('FAIL: migration %s did not apply: %s' % (f.name, e)); sys.exit(1)
fails = []
rows = db.execute("SELECT * FROM venues WHERE slug = 'soccer2'").fetchall()
if len(rows) != 1:
    fails.append('expected exactly one venue with slug soccer2, found %d' % len(rows))
else:
    r = rows[0]
    if r['public_board'] != 0:
        fails.append('public_board = %r (need 0)' % r['public_board'])
    if r['consent_required'] != 0:
        fails.append('consent_required = %r (need 0)' % r['consent_required'])
    if not r['name']:
        fails.append('venue has no name')
try:
    if db.execute("SELECT 1 FROM events WHERE slug = 'soccer2'").fetchone():
        fails.append('soccer2 also exists as an event (must be a venue)')
except sqlite3.Error:
    pass
if fails:
    print('FAIL'); [print(' -', x) for x in fails]; sys.exit(1)
print('PASS')
