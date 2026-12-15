#!/usr/bin/env python3
"""Oracle for nexus-office#123: tests/ledger_fixture.py build(path) writes a seeded v1 ledger shaped like the live file."""
import importlib, os, sqlite3, sys, tempfile
sys.path.insert(0, os.getcwd())
fails = []
EXPECTED = {'objectives': [['id', 'TEXT', 0, None, 1], ['name', 'TEXT', 1, None, 0], ['statement', 'TEXT', 1, None, 0], ['owner', 'TEXT', 0, None, 0], ['active', 'INTEGER', 1, '1', 0], ['autonomy_policy', 'TEXT', 1, "'{}'", 0], ['created_at', 'REAL', 1, None, 0]], 'plans': [['id', 'TEXT', 0, None, 1], ['objective_id', 'TEXT', 0, None, 0], ['name', 'TEXT', 1, None, 0], ['kind', 'TEXT', 1, None, 0], ['schedule', 'TEXT', 1, "'{}'", 0], ['inputs', 'TEXT', 1, "'{}'", 0], ['outputs', 'TEXT', 1, "'[]'", 0], ['budget', 'TEXT', 1, "'{}'", 0], ['resolution_policy', 'TEXT', 1, "'{}'", 0], ['resources', 'TEXT', 1, "'[]'", 0], ['enabled', 'INTEGER', 1, '1', 0], ['quarantined_at', 'REAL', 0, None, 0], ['created_at', 'REAL', 1, None, 0]], 'observations': [['id', 'TEXT', 0, None, 1], ['ts', 'REAL', 1, None, 0], ['source', 'TEXT', 1, None, 0], ['subject', 'TEXT', 0, None, 0], ['payload', 'TEXT', 1, "'{}'", 0], ['handled_by_task', 'TEXT', 0, None, 0]], 'tasks': [['id', 'TEXT', 0, None, 1], ['objective_id', 'TEXT', 0, None, 0], ['plan_id', 'TEXT', 0, None, 0], ['origin', 'TEXT', 1, None, 0], ['title', 'TEXT', 1, None, 0], ['reason', 'TEXT', 0, None, 0], ['impact', 'TEXT', 0, None, 0], ['risk', 'TEXT', 0, None, 0], ['cost_estimate', 'REAL', 0, None, 0], ['state', 'TEXT', 1, None, 0], ['dedupe_key', 'TEXT', 0, None, 0], ['decided_by', 'TEXT', 0, None, 0], ['decided_at', 'REAL', 0, None, 0], ['created_at', 'REAL', 1, None, 0]], 'flights': [['id', 'TEXT', 0, None, 1], ['task_id', 'TEXT', 0, None, 0], ['plan_id', 'TEXT', 1, None, 0], ['state', 'TEXT', 1, None, 0], ['lease_until', 'REAL', 0, None, 0], ['workspace', 'TEXT', 0, None, 0], ['pid', 'INTEGER', 0, None, 0], ['created_at', 'REAL', 1, None, 0], ['started_at', 'REAL', 0, None, 0], ['ended_at', 'REAL', 0, None, 0], ['result', 'TEXT', 0, None, 0], ['attempt', 'INTEGER', 1, '1', 0], ['resolution_step', 'TEXT', 0, None, 0]], 'artifacts': [['id', 'TEXT', 0, None, 1], ['flight_id', 'TEXT', 1, None, 0], ['kind', 'TEXT', 1, None, 0], ['ref', 'TEXT', 1, None, 0], ['sha', 'TEXT', 0, None, 0], ['created_at', 'REAL', 1, None, 0]], 'landings': [['id', 'TEXT', 0, None, 1], ['flight_id', 'TEXT', 1, None, 0], ['target', 'TEXT', 1, None, 0], ['expected_sha', 'TEXT', 0, None, 0], ['verify_flight_id', 'TEXT', 0, None, 0], ['state', 'TEXT', 1, None, 0], ['applied_sha', 'TEXT', 0, None, 0], ['created_at', 'REAL', 1, None, 0]], 'messages': [['id', 'TEXT', 0, None, 1], ['task_id', 'TEXT', 0, None, 0], ['from_flight', 'TEXT', 0, None, 0], ['to_kind', 'TEXT', 1, None, 0], ['to_ref', 'TEXT', 0, None, 0], ['body', 'TEXT', 1, None, 0], ['created_at', 'REAL', 1, None, 0], ['delivered_to_flight', 'TEXT', 0, None, 0], ['delivered_at', 'REAL', 0, None, 0]], 'gates': [['id', 'TEXT', 0, None, 1], ['task_id', 'TEXT', 0, None, 0], ['flight_id', 'TEXT', 0, None, 0], ['question', 'TEXT', 1, None, 0], ['options', 'TEXT', 1, "'[]'", 0], ['policy_reason', 'TEXT', 0, None, 0], ['answer', 'TEXT', 0, None, 0], ['answered_by', 'TEXT', 0, None, 0], ['answered_at', 'REAL', 0, None, 0], ['timeout_at', 'REAL', 0, None, 0], ['created_at', 'REAL', 1, None, 0]], 'events': [['id', 'INTEGER', 0, None, 1], ['ts', 'REAL', 1, None, 0], ['kind', 'TEXT', 1, None, 0], ['subject', 'TEXT', 0, None, 0], ['payload', 'TEXT', 1, "'{}'", 0], ['source', 'TEXT', 1, None, 0]], 'leases': [['resource', 'TEXT', 0, None, 1], ['holder_flight', 'TEXT', 1, None, 0], ['until', 'REAL', 1, None, 0]]}
ENGINE = {'plans', 'tasks', 'flights', 'artifacts', 'landings', 'events', 'leases'}
LEGACY = ('objectives', 'observations', 'messages', 'gates')
try:
    mod = importlib.import_module('tests.ledger_fixture')
    build = mod.build
except Exception as e:
    print('FAIL: cannot import tests.ledger_fixture.build: %r' % (e,)); sys.exit(1)
d = tempfile.mkdtemp()
p = os.path.join(d, 'ledger.sqlite')
try:
    build(p)
except Exception as e:
    print('FAIL: build raised %r' % (e,)); sys.exit(1)
if not os.path.exists(p):
    print('FAIL: build did not create the file'); sys.exit(1)
c = sqlite3.connect(p)
if c.execute('PRAGMA user_version').fetchone()[0] != 1:
    fails.append('user_version != 1')
tables = {r[0] for r in c.execute("select name from sqlite_master where type='table' and name not like 'sqlite_%'")}
if len(tables) != 11:
    fails.append('expected eleven tables, got %d: %s' % (len(tables), sorted(tables)))
if tables != set(EXPECTED):
    fails.append('table set differs from live v1: %s' % sorted(tables ^ set(EXPECTED)))
for n, cols in EXPECTED.items():
    if n in tables:
        got = [tuple(r[1:]) for r in c.execute('pragma table_info(%s)' % n)]
        if [tuple(x) for x in got] != [tuple(x) for x in cols]:
            fails.append('DDL of %s differs from live v1' % n)
def count(t, w=''):
    return c.execute('select count(*) from %s %s' % (t, w)).fetchone()[0]
for t in LEGACY:
    if t in tables and count(t) < 1:
        fails.append('legacy table %s has no row' % t)
for t in ('objectives', 'observations', 'gates'):
    if t in tables and count(t) != 1:
        fails.append('legacy table %s should have exactly one row' % t)
for t in ('plans', 'tasks', 'flights'):
    if t in tables and count(t) != 1:
        fails.append('%s should have exactly one row' % t)
if 'messages' in tables:
    if count('messages', 'where delivered_at is not null') != 1 or count('messages', 'where delivered_at is null') != 1:
        fails.append('messages need one delivered and one undelivered row')
if fails:
    print('FAIL'); [print(' -', x) for x in fails]; sys.exit(1)
print('PASS')
