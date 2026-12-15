"""Trusted-host queue: waits a lane cannot satisfy, run by the runner itself on this host.

A blocker that names one of the closed checks below never becomes a lane attempt. The runner process
(already on the host, as its user) runs the check, records a receipt, and posts the result to the issue:
pass -> the wait is done; FAIL_MAX failures -> a defect for a person.

A Done when may also name a date: "After 2099-01-01 AND <check>". The date is a gate on the check, not
a second wait: the check is not run before the date (next_at is no earlier than it), and a pass before
the date never marks the task done -- both the date and the check must hold. A wait with no date behaves
exactly as before.

Runs checks only. Never spawns a Codex/Claude lane, never writes code, never runs a command taken
verbatim from lane text: a tag maps to a fixed argv, and its one argument must be a plain identifier.
jobctl itself (Developer/Vaults/_meta/services/jobs/jobctl) is the existing host health tool; this queue
puts its directory on the runner's PATH for the check, never on a lane's.
"""
import json, os, re, subprocess, time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from . import store

JOBS_DIR = Path.home() / 'Developer/Vaults/_meta/services/jobs'
TBS = Path.home() / 'VaultsInternal/CodingVault/thinking-brain-school'
GUI_RUN = Path.home() / '.local/bin/gui-run'
TIMEOUT_S = 120
FAIL_MAX = 3
RECHECK_S = 3600  # after a failure: 1h, then 2h
ARG = re.compile(r'^[A-Za-z0-9._-]{1,120}$')
STUDIO_TZ = ZoneInfo('America/Los_Angeles')  # a bare date/time in a wait is Studio-local
# A date gate on a check: "After 2099-01-01 AND jobctl liveness ...". The first such date wins.
AFTER = re.compile(r'\bAfter\s+(\d{4}-\d{2}-\d{2}(?:[T ]\d{2}:\d{2}(?::\d{2})?(?:[+-]\d{2}:?\d{2}|Z)?)?)', re.I)

# Closed tag list: tag -> (pattern naming the check in blocker text, argv builder from its one argument).
TAGS = {
    'jobctl-liveness': (re.compile(r'jobctl\s+liveness(?:\s+--only\s+`?([\w.-]+))?', re.I),
                        lambda a: [str(JOBS_DIR / 'jobctl'), 'liveness'] + (['--only', a, '--json'] if a else [])),
    'publish-check': (re.compile(r'\bpublish-check\b|tbs-publish(?:\.py)?\s+--check', re.I),
                      lambda a: ['python3.12', str(TBS / 'bin/tbs-publish.py'), '--check']),
    'keychain-read': (re.compile(r'keychain (?:read|item)\W+(?:for\s+)?`?((?:(?<=`)|(?=[\w.]*[-_.]))[\w.-]+)', re.I),
                      lambda a: ['security', 'find-generic-password', '-s', a]),  # no -w: the secret is never read out
    'launchctl': (re.compile(r'launchctl\s+(?:print|list)\s+(?:gui/\d+/)?`?([\w.-]+)', re.I),
                  lambda a: ['launchctl', 'print', f'gui/{os.getuid()}/{a}']),
}
# gui-run is a context, not a check: it wraps one of the checks above in the host's GUI session.
GUI = re.compile(r'\bgui-run\b', re.I)

SCHEMA = """CREATE TABLE IF NOT EXISTS trusted_host_checks(
  id INTEGER PRIMARY KEY, task_id INTEGER NOT NULL, tag TEXT NOT NULL, arg TEXT NOT NULL, gui INTEGER NOT NULL,
  state TEXT NOT NULL DEFAULT 'pending', failures INTEGER NOT NULL DEFAULT 0, next_at REAL NOT NULL, created REAL NOT NULL,
  not_before REAL NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS trusted_host_receipts(
  id INTEGER PRIMARY KEY, check_id INTEGER NOT NULL, ran REAL NOT NULL, argv TEXT NOT NULL, rc INTEGER NOT NULL,
  output TEXT NOT NULL);"""


def ensure(db):
    db.executescript(SCHEMA)
    if 'not_before' not in [c[1] for c in db.execute('PRAGMA table_info(trusted_host_checks)')]:
        db.execute('ALTER TABLE trusted_host_checks ADD COLUMN not_before REAL NOT NULL DEFAULT 0')


def not_before(text):
    """Epoch seconds for the first "After <ISO date/time>" date gate in the text, or None when there is
    none or it does not parse. A naive value is read as Studio-local time, like intake deadlines."""
    m = AFTER.search(text or '')
    if not m:
        return None
    try:
        when = datetime.fromisoformat(m.group(1))
    except ValueError:
        return None
    if when.tzinfo is None:
        when = when.replace(tzinfo=STUDIO_TZ)
    return when.timestamp()


def match(text):
    """(tag, arg, gui) for the first closed check the text names, else None."""
    for tag, (pattern, _) in TAGS.items():
        m = pattern.search(text or '')
        if m:
            return tag, (m.group(1) or '') if m.groups() else '', bool(GUI.search(text or ''))
    return None


def argv(tag, arg, gui):
    if arg and not ARG.match(arg):
        raise ValueError(f'trusted-host argument {arg!r} is not a plain identifier')
    cmd = TAGS[tag][1](arg)
    return [str(GUI_RUN), ' '.join(cmd), f'runner-{tag}', str(TIMEOUT_S)] if gui else cmd


def enqueue(db, task_id, found, not_before=None):
    """One open check per task. Returns the check id. A date gate holds the check: next_at is no
    earlier than it, so the check is never run before the date. An existing pending check keeps its
    own gate; re-enqueueing never moves it."""
    ensure(db)
    row = db.execute("SELECT id FROM trusted_host_checks WHERE task_id=? AND state='pending'", (task_id,)).fetchone()
    if row:
        return row[0]
    tag, arg, gui = found
    now = time.time()
    gate = not_before or 0
    return db.execute('INSERT INTO trusted_host_checks(task_id,tag,arg,gui,next_at,created,not_before) VALUES(?,?,?,?,?,?,?)',
                      (task_id, tag, arg, int(gui), max(now, gate), now, gate)).lastrowid


def pending(db, task_id):
    ensure(db)
    return db.execute("SELECT 1 FROM trusted_host_checks WHERE task_id=? AND state='pending'", (task_id,)).fetchone() is not None


def run(cmd):
    env = dict(os.environ, PATH=f"{JOBS_DIR}{os.pathsep}{os.environ.get('PATH', '')}")
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=TIMEOUT_S, env=env, stdin=subprocess.DEVNULL)
        return p.returncode, (p.stdout + p.stderr)[-2000:]
    except subprocess.TimeoutExpired:
        return 124, f'check exceeded {TIMEOUT_S}s'
    except OSError as e:
        return 127, f'check did not start: {e}'


def work(db, comment, runner=run, now=None):
    """The one worker: run the single most overdue check. Returns the check row it ran, or None."""
    ensure(db)
    now = time.time() if now is None else now
    c = db.execute("SELECT * FROM trusted_host_checks WHERE state='pending' AND next_at<=? ORDER BY next_at, id LIMIT 1",
                   (now,)).fetchone()
    if not c:
        return None
    t = store.task(db, c['task_id'])
    try:
        cmd = argv(c['tag'], c['arg'], c['gui'])
        rc, out = runner(cmd)
    except ValueError as e:
        cmd, rc, out = [], 2, str(e)
    db.execute('INSERT INTO trusted_host_receipts(check_id,ran,argv,rc,output) VALUES(?,?,?,?,?)',
               (c['id'], now, json.dumps(cmd), rc, out))
    shown = ' '.join(cmd) or c['tag']
    if t is None or t['state'] != 'waiting':  # released, retired or closed meanwhile: the wait is moot
        db.execute("UPDATE trusted_host_checks SET state='moot' WHERE id=?", (c['id'],))
    elif rc == 0 and c['not_before'] and now < c['not_before']:
        # The check passed but its date gate has not been reached: the wait is not done. Park the
        # check at the gate instead of counting a pass, so the date AND the check both hold.
        db.execute('UPDATE trusted_host_checks SET next_at=? WHERE id=?', (c['not_before'], c['id']))
    elif rc == 0:
        db.execute("UPDATE trusted_host_checks SET state='passed' WHERE id=?", (c['id'],))
        note = f'Trusted-host check passed on the runner host: `{shown}` exited 0. The wait is done.'
        store.set_state(db, t['id'], 'done', note)
        comment(t['ref'], note)
    elif c['failures'] + 1 >= FAIL_MAX:
        db.execute("UPDATE trusted_host_checks SET state='failed', failures=failures+1 WHERE id=?", (c['id'],))
        note = (f'Defect: trusted-host check `{shown}` failed {FAIL_MAX} times on the runner host '
                f'(last exit {rc}): {" ".join(out.split())[:300]}. A person must fix the host; no lane can.')
        store.set_state(db, t['id'], store.NEEDS_PERSON, note)
        comment(t['ref'], note)
    else:
        db.execute('UPDATE trusted_host_checks SET failures=failures+1, next_at=? WHERE id=?',
                   (now + RECHECK_S * 2 ** c['failures'], c['id']))
    return c
