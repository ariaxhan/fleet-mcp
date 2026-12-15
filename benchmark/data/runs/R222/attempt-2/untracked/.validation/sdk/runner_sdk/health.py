"""Is the runner stuck? One read-only check, one alert per stuck episode, and a daily self-test.

`check(db)` lists every stuck condition (empty when healthy):
- running-no-process: a task in Running whose current attempt has no live process and no pending harvest (an attempt
  still launching, no pid yet and under LAUNCH_GRACE_S old, is not stuck; the loop's reclaim_lost clears the rest);
- waiting-overdue: a Waiting task more than 1h past its recheck time (a trusted-host check's next run, or the
  date a date-only wait names);
- signature-at-budget: a signature spent its budget today but its task is not stopped in Needs person (a loop);
- harvest-stale: a pending harvest job older than 1h;
- lock-dead-pid: a repo lock whose record names a dead pid.

`self_test(db)` re-verifies the 5 most recent done tasks on their surface, re-checks 1 waiting task and checks 1
Needs person deadline, and posts one record. A failed self-test sets `drain` (a record of the open failure, rechecked
hourly until a later self-test passes) and the loop files a repair for it; it never stops new work (Aria, Dec 9 2026:
a down dependency never stalls the whole queue). CLI: `python3.12 -m runner health [--self-test]` from the nexus-office checkout.

Operating mode (`get_mode` / `set_mode`, keys operating_mode* in the same health_state table): the runner and
its monitors share one mode, `running` or `offline-intentional`. Serve sets `running` on start; the deliberate-stop
path (`python3.12 -m runner mode --offline-intentional`, then `launchctl bootout`) sets `offline-intentional` so
a monitor can tell intentional-offline from unexpectedly-down (Dec 7, 2026: the health automation restarted the
runner after an intentional bootout because no mode existed). Unset means `running`.
"""
import json, re, time
from datetime import datetime

from . import locks, platform, store

OVERDUE_S = 3600
HARVEST_STALE_S = 3600
LAUNCH_GRACE_S = 1200  # an attempt row exists before its process: checkout + prompt prep took ~5m on tbs#543
SCHEMA = """CREATE TABLE IF NOT EXISTS health_state(key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS health_records(id INTEGER PRIMARY KEY, at REAL NOT NULL, kind TEXT NOT NULL,
  ok INTEGER NOT NULL, detail TEXT NOT NULL);"""
DATE = re.compile(r'\b(\d{4}-\d{2}-\d{2})\b')
WAIT_REF = re.compile(r'(?<![\w/.-])([\w.-]+/[\w.-]+)?#(\d+)')


def _readonly(db):
    return db.execute('PRAGMA query_only').fetchone()[0] == 1


def ensure(db):
    if not _readonly(db):
        db.executescript(SCHEMA)


def _table(db, name):
    return db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)).fetchone() is not None


def check(db, now=None, alive=platform.process_alive, lock_root=None):
    """[{kind, subject, detail}], empty when healthy. Reads only."""
    now = now or time.time()
    stuck = []
    for t in db.execute("SELECT id, ref FROM tasks WHERE state='running'").fetchall():
        a = store.last_attempt(db, t['id'])
        pending = a and _table(db, 'harvest_jobs') and db.execute(
            "SELECT 1 FROM harvest_jobs WHERE attempt_id=? AND status='pending'", (a['id'],)).fetchone()
        launching = a and a['ended'] is None and not a['pid'] and now - a['started'] < LAUNCH_GRACE_S
        if not a or (not pending and not launching and (a['ended'] is not None or not a['pid'] or not alive(a['pid']))):
            why = ('no attempt' if not a else 'attempt ended' if a['ended'] is not None
                   else f"launch never completed ({round((now - a['started']) / 60)}m, no pid)" if not a['pid']
                   else f"pid {a['pid']} not alive")
            stuck.append({'kind': 'running-no-process', 'subject': t['ref'], 'detail': why})
    host = {}
    if _table(db, 'trusted_host_checks'):
        host = {r['task_id']: r['next_at'] for r in db.execute("SELECT task_id, next_at FROM trusted_host_checks WHERE state='pending'")}
    for t in db.execute("SELECT id, ref, note FROM tasks WHERE state='waiting'").fetchall():
        due = host.get(t['id'])
        if due is None and not WAIT_REF.search(t['note'] or ''):
            dates = DATE.findall(t['note'] or '')
            if dates:  # a date-only wait is due the day after the latest date it names
                due = datetime.strptime(max(dates), '%Y-%m-%d').timestamp() + 86400
        if due and now - due > OVERDUE_S:
            stuck.append({'kind': 'waiting-overdue', 'subject': t['ref'],
                          'detail': f'{round((now - due) / 3600, 1)}h past its recheck time'})
    for sig, count in db.execute('SELECT signature, count FROM signature_counts WHERE day=? AND count>=?',
                                 (store.today(now), store.SIGNATURE_BUDGET)).fetchall():
        ref = json.loads(sig)[0]
        t = store.task_by_ref(db, ref)
        if t and t['state'] != store.NEEDS_PERSON:
            stuck.append({'kind': 'signature-at-budget', 'subject': ref,
                          'detail': f"{count} identical failures today and still {t['state']}"})
    if _table(db, 'harvest_jobs'):
        for j in db.execute("SELECT attempt_id, updated FROM harvest_jobs WHERE status='pending' AND updated<?",
                            (now - HARVEST_STALE_S,)).fetchall():
            stuck.append({'kind': 'harvest-stale', 'subject': f"attempt {j['attempt_id']}",
                          'detail': f"pending {round((now - j['updated']) / 3600, 1)}h"})
    root = lock_root or locks.ROOT
    for path in sorted(root.glob('*.lock')) if root.is_dir() else ():
        pid = locks._owner(path).get('pid')
        if pid and not alive(pid):
            stuck.append({'kind': 'lock-dead-pid', 'subject': path.name, 'detail': f'held by dead pid {pid}'})
    return stuck


def report(db, now=None, **kw):
    """The health shape: snapshot_at is always present, stuck is always a list."""
    now = now or time.time()
    return {'snapshot_at': datetime.fromtimestamp(now).isoformat(timespec='seconds'), 'stuck': check(db, now, **kw),
            'mode': get_mode(db, now)}


def _get(db, key, default=''):
    ensure(db)
    if not _table(db, 'health_state'):
        return default
    r = db.execute('SELECT value FROM health_state WHERE key=?', (key,)).fetchone()
    return r[0] if r else default


def _set(db, key, value):
    if _readonly(db):
        return
    ensure(db)
    db.execute('INSERT OR REPLACE INTO health_state(key, value) VALUES(?, ?)', (key, value))


def watch(db, alert, now=None, **kw):
    """check() plus ONE alert per stuck episode: nothing more while it stays stuck, re-armed once healthy."""
    stuck = check(db, now, **kw)
    if stuck and not _get(db, 'alerted'):
        alert('runner_stuck', f'{len(stuck)} condition(s)',
              '; '.join(f"{s['kind']} {s['subject']}: {s['detail']}" for s in stuck))
        _set(db, 'alerted', '1')
    elif not stuck and _get(db, 'alerted'):
        _set(db, 'alerted', '')
    return stuck


def draining(db):
    return _get(db, 'drain') != ''


MODES = ('running', 'offline-intentional')
MODE_KEYS = ('operating_mode', 'operating_mode_reason', 'operating_mode_set_by', 'operating_mode_set_at')


def get_mode(db, now=None):
    """The runner's operating mode, shared with its monitors: {'mode', 'reason', 'set_by', 'set_at'}.

    Stored in health_state (operating_mode* keys). Unset means 'running': every install predating modes,
    and every serve start, is running. 'offline-intentional' is set only by the deliberate-stop path
    (`python3.12 -m runner mode --offline-intentional`) before the operator boots the service out, so a
    monitor can tell intentional-offline from unexpectedly-down. Read-only safe: no table is created,
    and an unknown stored value falls back to 'running' (fail toward alerting, never toward silence).
    """
    if not _table(db, 'health_state'):
        return {'mode': 'running', 'reason': '', 'set_by': '', 'set_at': ''}
    row = {r[0]: r[1] for r in db.execute(
        'SELECT key, value FROM health_state WHERE key IN (?, ?, ?, ?)', MODE_KEYS)}
    mode = row.get('operating_mode', '') or 'running'
    return {'mode': mode if mode in MODES else 'running',
            'reason': row.get('operating_mode_reason', ''),
            'set_by': row.get('operating_mode_set_by', ''),
            'set_at': row.get('operating_mode_set_at', '')}


def set_mode(db, mode, reason='', set_by='', now=None):
    """Set the operating mode. Raises ValueError on an unknown mode or a read-only database.

    Deliberate stop (the only path that sets offline-intentional), from the nexus-office checkout:
        python3.12 -m runner mode --offline-intentional --reason '<why>' --by '<name>'
        launchctl bootout gui/$(id -u)/com.nexus.runner
    Restarting (serve start) sets mode=running again automatically; never set offline-intentional
    from inside the runner itself, it cannot tell an intentional bootout from a crash.
    """
    if mode not in MODES:
        raise ValueError(f'unknown operating mode: {mode!r} (expected one of {", ".join(MODES)})')
    if _readonly(db):
        raise ValueError('set_mode requires a writable database')
    now = now or time.time()
    ensure(db)
    values = {'operating_mode': mode, 'operating_mode_reason': reason,
              'operating_mode_set_by': set_by,
              'operating_mode_set_at': datetime.fromtimestamp(now).isoformat(timespec='seconds')}
    for key, value in values.items():
        db.execute('INSERT OR REPLACE INTO health_state(key, value) VALUES(?, ?)', (key, value))
    return {'mode': mode, 'reason': reason, 'set_by': set_by, 'set_at': values['operating_mode_set_at']}


def self_test_due(db, now=None):
    """Once a day; hourly while draining, so a transient failure does not hold the runner for a day."""
    now = now or time.time()
    if draining(db):
        return now - float(_get(db, 'self_test_at', '0')) >= 3600
    return _get(db, 'self_test_day') != store.today(now)


def self_test(db, reverify, recheck, alert, now=None):
    """reverify(task, attempt) -> None when the done claim still holds, else why not; recheck(task) -> its wake
    condition (bool). One record; on failure drain and alert once, a later pass clears the drain."""
    if _readonly(db):
        raise ValueError('self_test requires a writable scratch or runner database')
    now = now or time.time()
    ensure(db)
    # A stale done claim must eventually leave the sample so a drain can recover.
    for r in db.execute("SELECT key FROM health_state WHERE key LIKE 'selftest_fail:%'").fetchall():
        t = store.task_by_ref(db, r[0][len('selftest_fail:'):])
        if not t or t['state'] != 'done':
            db.execute('DELETE FROM health_state WHERE key=?', (r[0],))
    findings, failures = [], []
    done = db.execute("""SELECT t.*, a.id AS attempt_id, a.summary AS attempt_summary FROM tasks t
        JOIN attempts a ON a.id=(SELECT max(id) FROM attempts WHERE task_id=t.id AND outcome='done')
        WHERE t.state='done' ORDER BY t.updated DESC LIMIT 5""").fetchall()
    for t in map(store.row, done):
        try:
            why = reverify(t, t['attempt_summary'])
        except Exception as e:  # noqa: BLE001 - a check that cannot run is a failed check
            why = f'{type(e).__name__}: {e}'
        findings.append({'reverify': t['ref'], 'ok': not why, 'why': why or ''})
        if why:
            failures.append(f"{t['ref']}: {why}")
            key = f"selftest_fail:{t['ref']}"
            count = int(_get(db, key, '0')) + 1
            _set(db, key, str(count))
            if count >= 3:
                store.set_state(db, t['id'], store.NEEDS_PERSON,
                                f'self-test failed 3 times on done surface: {why}')
                db.execute('DELETE FROM health_state WHERE key=?', (key,))
        else:
            db.execute('DELETE FROM health_state WHERE key=?', (f"selftest_fail:{t['ref']}",))
    w = store.row(db.execute("SELECT * FROM tasks WHERE state='waiting' ORDER BY updated LIMIT 1").fetchone())
    if w:
        try:
            findings.append({'recheck': w['ref'], 'wakes': bool(recheck(w))})
        except Exception as e:  # noqa: BLE001
            failures.append(f"recheck {w['ref']}: {type(e).__name__}: {e}")
    n = store.row(db.execute(f"SELECT * FROM tasks WHERE state='{store.NEEDS_PERSON}' AND deadline>0 "
                             'ORDER BY deadline LIMIT 1').fetchone())
    if n:  # an overdue answer is a finding for the person, not a runner failure
        findings.append({'deadline': n['ref'], 'overdue': n['deadline'] < now,
                         'due': datetime.fromtimestamp(n['deadline']).isoformat(timespec='seconds')})
    ok = not failures
    ensure(db)
    db.execute('INSERT INTO health_records(at, kind, ok, detail) VALUES(?, ?, ?, ?)',
               (now, 'self-test', int(ok), json.dumps({'findings': findings, 'failures': failures})))
    _set(db, 'self_test_day', store.today(now))
    _set(db, 'self_test_at', str(now))
    if ok:
        _set(db, 'drain', '')
    elif not draining(db):
        _set(db, 'drain', '; '.join(failures)[:2000])
        alert('self_test_failed', 'runner repairing, work continues', '; '.join(failures))
    return {'ok': ok, 'findings': findings, 'failures': failures}
