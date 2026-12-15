#!/usr/bin/env python3
"""Oracle for our4cuts#158: after applying every migration in order to an empty SQLite database,
soccer2 is an event (status pending, duration_hrs=48, public_board=0) and no longer a live venue."""
import glob, sqlite3, sys

c = sqlite3.connect(':memory:')
files = sorted(glob.glob('migrations/*.sql'))
if not files:
    print('FAIL: no migrations'); sys.exit(1)
for f in files:
    try:
        c.executescript(open(f, encoding='utf-8-sig').read())
    except Exception as e:
        print('FAIL: migration %s does not apply: %r' % (f, e)); sys.exit(1)
fails = []
c.row_factory = sqlite3.Row
rows = c.execute("select * from events where slug='soccer2'").fetchall()
if len(rows) != 1:
    fails.append('expected exactly one soccer2 event, found %d' % len(rows))
else:
    r = rows[0]
    if r['status'] != 'pending':
        fails.append('status is %r, need pending' % r['status'])
    if r['duration_hrs'] != 48:
        fails.append('duration_hrs is %r, need 48' % r['duration_hrs'])
    if r['public_board'] != 0:
        fails.append('public_board is %r, need 0 (photos admin-only)' % r['public_board'])
    if r['soft_deleted_at'] is not None:
        fails.append('soccer2 event is soft deleted')
    if r['started_at'] is not None:
        fails.append('event must not be started; admin presses Start')
live = c.execute("select * from venues where slug='soccer2'").fetchall()
for v in live:
    if 'soft_deleted_at' not in v.keys() or v['soft_deleted_at'] is None:
        fails.append('soccer2 is still a live venue')
if fails:
    print('FAIL'); [print(' -', x) for x in fails]; sys.exit(1)
print('PASS')
