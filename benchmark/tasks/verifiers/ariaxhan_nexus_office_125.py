#!/usr/bin/env python3
"""Oracle for nexus-office#125 (ledger upgrade parity), derived from the brief's Done list.

Behavioural: builds the #123 v1 fixture (tests/ledger_fixture.build), upgrades it through Ledger(),
and checks (1) sqlite_master parity (tables, columns, indexes, triggers) with a fresh ledger,
(2) event counts equal seeded legacy row counts and one radio.delivered per delivered message,
(3) ledger.sqlite.bak-1 exists beside the file and opens at user_version 1, (4) integrity_check() == [],
(5) python3 -m unittest tests.test_ledger is green.
"""
import os, shutil, sqlite3, subprocess, sys, tempfile

sys.path.insert(0, os.getcwd())
fails = []
d = tempfile.mkdtemp(prefix='oracle-parity-')
try:
    try:
        from nexus.ledger import Ledger
        from tests.ledger_fixture import build
    except Exception as e:
        print('FAIL: import error: %r' % (e,)); sys.exit(1)
    path = os.path.join(d, 'ledger.sqlite')
    build(path)
    c = sqlite3.connect(path)
    seeded = {t: c.execute('SELECT count(*) FROM %s' % t).fetchone()[0]
              for t in ('objectives', 'observations', 'messages', 'gates')}
    delivered = c.execute('SELECT count(*) FROM messages WHERE delivered_at IS NOT NULL').fetchone()[0]
    c.close()
    fresh = os.path.join(d, 'fresh.sqlite')
    Ledger(fresh).close()
    try:
        led = Ledger(path)
    except Exception as e:
        print('FAIL: upgrading the v1 fixture through Ledger() raised %r' % (e,)); sys.exit(1)

    def shape(p):
        conn = sqlite3.connect(p)
        objs = conn.execute("SELECT type,name,tbl_name FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' "
                            "ORDER BY type,name").fetchall()
        cols = {n: [r[1] for r in conn.execute('PRAGMA table_info("%s")' % n)] for t, n, _ in objs if t == 'table'}
        conn.close()
        return objs, {k: sorted(v) for k, v in cols.items()}
    a, b = shape(path), shape(fresh)
    if a[0] != b[0]:
        fails.append('sqlite_master objects differ from fresh: %s' % sorted(set(a[0]) ^ set(b[0])))
    if a[1] != b[1]:
        fails.append('table columns differ from fresh: %s' % [k for k in set(a[1]) | set(b[1]) if a[1].get(k) != b[1].get(k)])
    got = dict(led.conn.execute("SELECT kind,count(*) FROM events WHERE kind IN "
                                "('objective','observation','radio.message','gate','radio.delivered') GROUP BY kind").fetchall())
    want = {'objective': seeded['objectives'], 'observation': seeded['observations'],
            'radio.message': seeded['messages'], 'gate': seeded['gates'], 'radio.delivered': delivered}
    if delivered != 1:
        fails.append('fixture expected to hold one delivered message, has %d' % delivered)
    if got != want:
        fails.append('event counts %s != seeded legacy counts %s' % (got, want))
    ip = led.integrity_check()
    if ip != []:
        fails.append('integrity_check not empty: %r' % (ip,))
    led.close()
    bak = path + '.bak-1'
    if not os.path.exists(bak):
        fails.append('ledger.sqlite.bak-1 missing')
    else:
        bc = sqlite3.connect(bak)
        v = bc.execute('PRAGMA user_version').fetchone()[0]
        bc.close()
        if v != 1:
            fails.append('bak-1 user_version %s != 1' % v)
finally:
    shutil.rmtree(d, ignore_errors=True)

r = subprocess.run([sys.executable, '-m', 'unittest', 'tests.test_ledger'], capture_output=True, text=True, timeout=50)
if r.returncode != 0:
    fails.append('python3 -m unittest tests.test_ledger failed: ' + r.stderr[-300:])
if fails:
    print('FAILURES:'); [print(' - ' + f) for f in fails]; sys.exit(1)
print('PASS')
