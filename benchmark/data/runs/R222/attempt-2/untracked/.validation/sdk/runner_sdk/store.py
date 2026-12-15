"""One SQLite file: tasks and attempts. WAL, short transactions."""
import json, os, re, sqlite3, subprocess, time
from pathlib import Path

from . import platform

HOME = platform.data_home()
OWNER = 'user'
ATTEMPT_ENDED = lambda db, attempt_id, outcome, summary: None
SCHEMA = """
CREATE TABLE IF NOT EXISTS wait_rechecks(task_id INTEGER PRIMARY KEY, count INTEGER NOT NULL, last_at REAL NOT NULL);
CREATE TABLE IF NOT EXISTS split_children(parent_ref TEXT NOT NULL, done_when TEXT NOT NULL, child_ref TEXT NOT NULL, PRIMARY KEY(parent_ref,done_when));
CREATE TABLE IF NOT EXISTS label_mirror_retry(id INTEGER PRIMARY KEY, ref TEXT NOT NULL, op TEXT NOT NULL, labels TEXT NOT NULL, attempts INTEGER NOT NULL DEFAULT 0, created REAL NOT NULL);
CREATE TABLE IF NOT EXISTS tasks(
  id INTEGER PRIMARY KEY, source TEXT NOT NULL, ref TEXT NOT NULL UNIQUE, title TEXT NOT NULL,
  body_hash TEXT NOT NULL, repo TEXT NOT NULL, state TEXT NOT NULL DEFAULT 'ready',
  attempts INTEGER NOT NULL DEFAULT 0, note TEXT NOT NULL DEFAULT '', updated REAL NOT NULL);
CREATE TABLE IF NOT EXISTS attempts(
  id INTEGER PRIMARY KEY, task_id INTEGER NOT NULL REFERENCES tasks(id), started REAL NOT NULL,
  ended REAL, outcome TEXT, log_path TEXT NOT NULL, summary TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS task_dependencies(
  ref TEXT NOT NULL, dependency_ref TEXT NOT NULL, PRIMARY KEY(ref, dependency_ref));
CREATE TABLE IF NOT EXISTS split_dependencies(
  ref TEXT NOT NULL, dependency_ref TEXT NOT NULL, PRIMARY KEY(ref, dependency_ref));
CREATE TABLE IF NOT EXISTS state_history(
  id INTEGER PRIMARY KEY, task TEXT NOT NULL, timestamp REAL NOT NULL, from_state TEXT, to_state TEXT NOT NULL,
  reason TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS deleted_receipts(
  ref TEXT NOT NULL, deleted REAL NOT NULL, reason TEXT NOT NULL, row TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS signature_counts(
  signature TEXT NOT NULL, day TEXT NOT NULL, count INTEGER NOT NULL, PRIMARY KEY(signature, day));
CREATE TABLE IF NOT EXISTS failure_streaks(
  task_ref TEXT PRIMARY KEY, signature TEXT NOT NULL, count INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS fix_releases(
  ref TEXT NOT NULL, body_hash TEXT NOT NULL, probe TEXT NOT NULL, at REAL NOT NULL,
  PRIMARY KEY(ref, body_hash, probe));
CREATE TABLE IF NOT EXISTS escalation_ladder(
  id INTEGER PRIMARY KEY, task_ref TEXT NOT NULL, step INTEGER NOT NULL,
  result TEXT NOT NULL, detail TEXT NOT NULL DEFAULT '', at REAL NOT NULL);
CREATE TABLE IF NOT EXISTS root_cause_filings(
  signature TEXT PRIMARY KEY, ref TEXT NOT NULL, filed TEXT NOT NULL, at REAL NOT NULL);
CREATE TABLE IF NOT EXISTS filing_signatures(
  signature TEXT PRIMARY KEY, filed_ref TEXT NOT NULL, filed_at REAL NOT NULL);
CREATE TABLE IF NOT EXISTS attempt_accounting(
  attempt_id INTEGER PRIMARY KEY, accounted_at REAL NOT NULL);
CREATE TABLE IF NOT EXISTS state_comments(
  task_id INTEGER PRIMARY KEY, key TEXT NOT NULL, posted REAL NOT NULL);
CREATE TABLE IF NOT EXISTS harvest_jobs(
  attempt_id INTEGER PRIMARY KEY, task_id INTEGER NOT NULL, path TEXT NOT NULL, result_path TEXT,
  log_path TEXT NOT NULL, why TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'pending',
  tries INTEGER NOT NULL DEFAULT 0, error TEXT NOT NULL DEFAULT '', updated REAL NOT NULL);
"""
# The five states. The DB is the only truth; GitHub labels are a mirror the runner writes and never reads.
STATES = ('ready', 'running', 'waiting', 'needs-human', 'done')  # waiting: a thing clears it; needs-human: a person does
NEEDS_PERSON = 'needs-human'
# Every state write goes through these triggers, whichever module issues the UPDATE: an unknown state aborts,
# and every transition lands in state_history with the task's note as its reason.
TRIGGERS = """
CREATE TRIGGER IF NOT EXISTS tasks_wait_rechecks_reset AFTER UPDATE OF state ON tasks
  WHEN OLD.state='waiting' AND NEW.state!='waiting' BEGIN
  DELETE FROM wait_rechecks WHERE task_id=NEW.id;
END;
CREATE TRIGGER IF NOT EXISTS tasks_state_insert BEFORE INSERT ON tasks
  WHEN NEW.state NOT IN ({states}) BEGIN SELECT RAISE(ABORT, 'unknown task state'); END;
CREATE TRIGGER IF NOT EXISTS tasks_state_update BEFORE UPDATE OF state ON tasks
  WHEN NEW.state NOT IN ({states}) BEGIN SELECT RAISE(ABORT, 'unknown task state'); END;
CREATE TRIGGER IF NOT EXISTS tasks_history_insert AFTER INSERT ON tasks BEGIN
  INSERT INTO state_history(task,timestamp,from_state,to_state,reason) VALUES(NEW.ref,(julianday('now')-2440587.5)*86400.0,NULL,NEW.state,NEW.note);
END;
CREATE TRIGGER IF NOT EXISTS tasks_history_update AFTER UPDATE OF state ON tasks WHEN NEW.state != OLD.state BEGIN
  INSERT INTO state_history(task,timestamp,from_state,to_state,reason) VALUES(NEW.ref,(julianday('now')-2440587.5)*86400.0,OLD.state,NEW.state,NEW.note);
END;
""".format(states=', '.join(f"'{s}'" for s in STATES))
SIGNATURE_BUDGET = 3  # identical failures per signature per day
TASK_BUDGET = 9  # failed attempts per task per day, across signatures


# A queued task pinned to one lane (Aria, Dec 10 2026 19:54 PT: drag moves a task between lanes and reorders within a
# lane, and the move changes the real assignment in the runner). rank orders the tasks queued on one lane.
TASK_LANES = ('CREATE TABLE IF NOT EXISTS task_lanes(task_id INTEGER PRIMARY KEY, lane_id TEXT NOT NULL, '
              'rank REAL NOT NULL, at REAL NOT NULL)')


def connect(path=None):
    path = Path(path or HOME / 'runner.sqlite')
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=30, isolation_level=None)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA journal_mode=WAL')
    db.executescript(SCHEMA)
    if 'size' not in [c[1] for c in db.execute('PRAGMA table_info(tasks)')]:
        db.execute('ALTER TABLE tasks ADD COLUMN size INTEGER NOT NULL DEFAULT 0')
    if 'pid' not in [c[1] for c in db.execute('PRAGMA table_info(attempts)')]:
        db.execute('ALTER TABLE attempts ADD COLUMN pid INTEGER')
        db.execute('ALTER TABLE attempts ADD COLUMN result_path TEXT')
    if 'process_identity' not in [c[1] for c in db.execute('PRAGMA table_info(attempts)')]:
        db.execute('ALTER TABLE attempts ADD COLUMN process_identity TEXT')
    if 'account' not in [c[1] for c in db.execute('PRAGMA table_info(attempts)')]:
        db.execute("ALTER TABLE attempts ADD COLUMN account TEXT NOT NULL DEFAULT ''")
    if 'lane_id' not in [c[1] for c in db.execute('PRAGMA table_info(attempts)')]:  # triage.assign_lane
        db.execute("ALTER TABLE attempts ADD COLUMN lane_id TEXT NOT NULL DEFAULT ''")
    db.execute(TASK_LANES)  # triage.move: a queued task's lane pin, honored at pick and at start
    if 'options' not in [c[1] for c in db.execute('PRAGMA table_info(tasks)')]:
        db.execute("ALTER TABLE tasks ADD COLUMN options TEXT NOT NULL DEFAULT '[]'")  # blocker choices, JSON list
    if 'priority' not in [c[1] for c in db.execute('PRAGMA table_info(tasks)')]:  # runner/triage.py
        db.execute('ALTER TABLE tasks ADD COLUMN priority INTEGER NOT NULL DEFAULT 3')
        db.execute("ALTER TABLE tasks ADD COLUMN prio_reason TEXT NOT NULL DEFAULT ''")
        db.execute('ALTER TABLE tasks ADD COLUMN created REAL')
        db.execute('UPDATE tasks SET created=updated')
    if 'owner' not in [c[1] for c in db.execute('PRAGMA table_info(tasks)')]:  # owner or a workspace PEOPLE name
        db.execute("ALTER TABLE tasks ADD COLUMN owner TEXT NOT NULL DEFAULT '" + OWNER.replace("'", "''") + "'")
    if 'hold_dependencies' not in [c[1] for c in db.execute('PRAGMA table_info(tasks)')]:
        db.execute("ALTER TABLE tasks ADD COLUMN hold_dependencies TEXT NOT NULL DEFAULT ''")
    if 'triage' not in [c[1] for c in db.execute('PRAGMA table_info(tasks)')]:  # runner/mode.py one-line record
        db.execute("ALTER TABLE tasks ADD COLUMN triage TEXT NOT NULL DEFAULT ''")
    if 'dependency_note' not in [c[1] for c in db.execute('PRAGMA table_info(tasks)')]:
        db.execute("ALTER TABLE tasks ADD COLUMN dependency_note TEXT NOT NULL DEFAULT ''")
    if 'split_parent' not in [c[1] for c in db.execute('PRAGMA table_info(tasks)')]:
        db.execute("ALTER TABLE tasks ADD COLUMN split_parent INTEGER NOT NULL DEFAULT 0")
    if 'deadline' not in [c[1] for c in db.execute('PRAGMA table_info(tasks)')]:  # a Needs person answer is due by
        db.execute('ALTER TABLE tasks ADD COLUMN deadline REAL NOT NULL DEFAULT 0')
    if 'who' not in [c[1] for c in db.execute('PRAGMA table_info(tasks)')]:  # contract Who can do it, for the lane gate
        db.execute("ALTER TABLE tasks ADD COLUMN who TEXT NOT NULL DEFAULT ''")
    if 'ref' not in [c[1] for c in db.execute('PRAGMA table_info(harvest_jobs)')]:  # the issue a job belongs to
        db.execute('ALTER TABLE harvest_jobs ADD COLUMN ref TEXT')
    db.executescript(TRIGGERS)
    return db


def connect_readonly(path=None):
    """Open an existing ledger without schema installation or journal changes."""
    path = Path(path or HOME / 'runner.sqlite').resolve()
    if not path.is_file():
        raise FileNotFoundError(f'runner database does not exist: {path}')
    db = sqlite3.connect(path.as_uri() + '?mode=ro', uri=True, timeout=30, isolation_level=None)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA query_only=ON')
    return db


def upsert(db, source, ref, title, body_hash, repo, state='ready', note='', size=0, reopened_at=0, options=None):
    """Create once per source item; requeue when the source changed, or when a done task's
    source was reopened after the task last moved. Returns 'new'|'changed'|'reopened'|None.
    options: blocker choices to store; None leaves the stored options untouched (a normal
    task's lane-set options survive a body change)."""
    row = db.execute('SELECT id, body_hash, state, updated, hold_dependencies, note FROM tasks WHERE ref=?', (ref,)).fetchone()
    now = time.time()
    if row is None:
        db.execute('INSERT INTO tasks(source,ref,title,body_hash,repo,state,note,size,updated,created,options,owner) '
                   'VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',
                   (source, ref, title, body_hash, repo, state, note, size, now, now, json.dumps(options or []), OWNER))
        return 'new'
    if row['body_hash'] == body_hash:
        if row['state'] == 'done' and reopened_at > (row['updated'] or 0):
            db.execute('UPDATE tasks SET title=?, state=?, attempts=0, note=?, size=?, updated=? WHERE id=?',
                       (title, state, note or 'reopened at source', size, now, row['id']))
            if options is not None:
                db.execute('UPDATE tasks SET options=? WHERE id=?', (json.dumps(options), row['id']))
            return 'reopened'
        return None
    if row['state'] == 'waiting' and row['hold_dependencies'] != '' and not (row['note'] or '').startswith('runner:off'):
        # A dependency hold is released by its dependency, never by edits to its own brief/labels.
        # A runner:off hold is the label's, so removing the label re-sorts it (Dec 9 2026: 7 tasks
        # sat "on hold" with no label because a leftover {} dependency map swallowed the release).
        db.execute('UPDATE tasks SET title=?, body_hash=? WHERE id=?', (title, body_hash, row['id']))
        return None
    if row['state'] == 'running':  # pick up the change after this attempt
        db.execute('UPDATE tasks SET title=?, updated=? WHERE id=?', (title, now, row['id']))
        return None
    db.execute('UPDATE tasks SET title=?, body_hash=?, state=?, note=?, size=?, updated=? WHERE id=?',
               (title, body_hash, state, note, size, now, row['id']))
    if options is not None:
        db.execute('UPDATE tasks SET options=? WHERE id=?', (json.dumps(options), row['id']))
    return 'changed'


# A task row never deleted for a closed source while a live attempt or a queued harvest still belongs to it
# (a delete there frees the INTEGER PRIMARY KEY for reuse by a different issue). Shared by intake's
# retire_missing and the close-watcher; `t` is the tasks alias.
IN_FLIGHT = "(t.state='running' OR EXISTS (SELECT 1 FROM harvest_jobs h WHERE h.task_id=t.id AND h.status='pending'))"


def retire_missing(db, source, open_refs):
    """A task whose source item is no longer open (closed or deleted) is deleted with a receipt kept. A task in
    flight (IN_FLIGHT) is deferred to a later tick, re-checked inside the delete transaction so a claim between
    selection and delete is protected."""
    rows = db.execute(f"SELECT id, ref FROM tasks t WHERE source=? AND state!='done' AND NOT {IN_FLIGHT}",
                      (source,)).fetchall()
    gone = [r for r in rows if r['ref'] not in open_refs]
    if not gone:
        return 0
    own = not db.in_transaction
    if own:
        db.execute('BEGIN IMMEDIATE')
    try:
        n = 0
        for r in gone:
            if db.execute(f"SELECT 1 FROM tasks t WHERE id=? AND ref=? AND state!='done' AND NOT {IN_FLIGHT}",
                          (r['id'], r['ref'])).fetchone():
                delete(db, r['id'], 'source closed or deleted')
                n += 1
        if own:
            db.execute('COMMIT')
    except BaseException:
        if own:
            db.execute('ROLLBACK')
        raise
    return n


def delete(db, task_id, reason):
    """Delete one task, keeping its full row (and attempt count) as a receipt. Attempts stay as history."""
    row = task(db, task_id)
    if row is None:
        return
    receipt = dict(row, attempt_rows=db.execute('SELECT COUNT(*) FROM attempts WHERE task_id=?', (task_id,)).fetchone()[0])
    db.execute('INSERT INTO deleted_receipts(ref,deleted,reason,row) VALUES(?,?,?,?)',
               (row['ref'], time.time(), reason, json.dumps(receipt)))
    db.execute('INSERT INTO state_history(task,timestamp,from_state,to_state,reason) VALUES(?,?,?,?,?)',
               (row['ref'], time.time(), row['state'], 'deleted', reason))
    for table, col in (('task_dependencies', 'ref'), ('split_dependencies', 'ref')):
        db.execute(f'DELETE FROM {table} WHERE lower({col})=?', (row['ref'].lower(),))
    db.execute('DELETE FROM state_comments WHERE task_id=?', (task_id,))
    db.execute('DELETE FROM tasks WHERE id=?', (task_id,))


_WRAPPERS = re.compile(r'^(?:Wait rechecked \d+ times without clearing: |Prerequisite already satisfied at hold time;'
                       r'.*?Wait was: |Wait moved to a host lane that can run the check[^.]*\. Was: )', re.S)
_LADDER_TAG = re.compile(r' ?\[ladder(?: step \d+)?: [^\]]*\]')
GENERIC_WAIT = re.compile(r'^(?:failure budget spent|\d+ failed attempts today; no more until a person releases it\.'
                          r'(?: (?:History|Last failure):\s*)?)$', re.I)


def wait_blocker(note):
    """The blocker a waiting note names, without the wrappers each recheck/ladder pass prepends
    (Aria, Dec 10 2026: every waiting task records why, in plain words, not buried under repeats)."""
    text = (note or '').strip()
    while True:
        stripped = _WRAPPERS.sub('', text, count=1).strip()
        if stripped == text:
            break
        text = stripped
    return _LADDER_TAG.sub('', text).strip()


def wait_note(db, task_id, note):
    """A waiting note always leads with a plain-words blocker: wrappers collapse to the newest one, ladder tags
    to the last, and a generic or empty reason ('failure budget spent') carries the last failure it stands for."""
    note = (note or '').strip()
    blocker = wait_blocker(note)
    lead = ''
    match = _WRAPPERS.match(note)
    if match and match.group(0).startswith('Wait rechecked'):
        lead = 'Wait rechecked 3 times without clearing: '
    tags = _LADDER_TAG.findall(note)
    held = db.execute('SELECT hold_dependencies, dependency_note FROM tasks WHERE id=?', (task_id,)).fetchone()
    if (not blocker or GENERIC_WAIT.match(blocker)) and held:
        try:
            open_refs = [f'{r} ({v} at hold time)' for r, v in json.loads(held[0] or '{}').items() if v != 'CLOSED']
        except (ValueError, AttributeError):
            open_refs = []
        if open_refs or held[1]:
            named = 'waits on ' + '; '.join(open_refs + ([held[1]] if held[1] else []))
            blocker = f'{blocker.rstrip(". ")}; {named}' if blocker else named
    if not blocker or GENERIC_WAIT.match(blocker):
        last = db.execute('SELECT outcome, summary FROM attempts WHERE task_id=? AND ended IS NOT NULL '
                          'AND summary!=\'\' ORDER BY id DESC LIMIT 1', (task_id,)).fetchone()
        if last:
            detail = f'last failure ({last[0]}): {last[1][:400]}'
        else:
            detail = 'no blocker named by the caller and no failed attempt on record'
        blocker = f'{blocker.rstrip(". ")}; {detail}' if blocker else f'waiting: {detail}'
    return (lead + blocker + (tags[-1] if tags else '')).strip()


def normalize_waits(db):
    """Backfill: rewrite every waiting note to its plain-words blocker (wait_note) without a state change.
    Returns the number rewritten. Idempotent: an already normal note is left alone."""
    changed = 0
    for task_id, note in db.execute("SELECT id, note FROM tasks WHERE state='waiting'").fetchall():
        normal = wait_note(db, task_id, note)
        if normal != note:
            db.execute('UPDATE tasks SET note=? WHERE id=? AND state=?', (normal, task_id, 'waiting'))
            changed += 1
    return changed


def set_state(db, task_id, state, note=None):
    assert state in STATES
    if state == 'waiting':
        note = wait_note(db, task_id, note if note is not None else
                         ((db.execute('SELECT note FROM tasks WHERE id=?', (task_id,)).fetchone() or [''])[0]))
    if state in ('waiting', 'needs-human'):  # never a status-only hold (Aria, Dec 12 2026)
        from . import self_heal
        note = self_heal.require_fix(db, task_id, state, note)
    if note is None:
        db.execute('UPDATE tasks SET state=?, updated=? WHERE id=?', (state, time.time(), task_id))
    else:
        db.execute('UPDATE tasks SET state=?, note=?, updated=? WHERE id=?', (state, note, time.time(), task_id))


def today(now=None):
    return time.strftime('%Y-%m-%d', time.localtime(now))


def normalize(summary):
    """Case, whitespace and numbers (attempt ids, dates, counts) do not make a failure different."""
    text = ' '.join((summary or '').lower().split())
    text = re.sub(r'\S*/\S*|[0-9a-f]{7,}', '#', text)
    return re.sub(r'\d+', '#', text)[:200]


def signature(ref, outcome, summary):
    """(task ref, outcome, first 200 chars of the normalized summary), as one key.
    A blocker's summary is the agent's own prose and is reworded every attempt
    (kernel-claude#280, Dec 10: 8 consecutive blockers on one cause, no two alike), so a
    blocker keys on the outcome alone: three blockers in a row on one task stop it."""
    return json.dumps([ref, outcome, '' if outcome == 'blocker' else normalize(summary)])


def count_signature(db, sig, day=None):
    row = db.execute('SELECT count FROM signature_counts WHERE signature=? AND day=?', (sig, day or today())).fetchone()
    return row[0] if row else 0


def increment_signature(db, sig, day=None):
    db.execute('INSERT INTO signature_counts(signature,day,count) VALUES(?,?,1) '
               'ON CONFLICT(signature,day) DO UPDATE SET count=count+1', (sig, day or today()))
    return count_signature(db, sig, day)


def signature_at_budget(db, sig, day=None):
    return count_signature(db, sig, day) >= SIGNATURE_BUDGET


def failures_today(db, ref, day=None):
    """Failed attempts of one task today: the sum of its signature counts."""
    rows = db.execute('SELECT signature, count FROM signature_counts WHERE day=?', (day or today(),)).fetchall()
    return sum(c for s, c in rows if json.loads(s)[0] == ref)


def streak_count(db, ref):
    r = db.execute('SELECT count FROM failure_streaks WHERE task_ref=?', (ref,)).fetchone()
    return r[0] if r else 0


def budget_spent(db, ref):
    counts = [c for s, c in db.execute('SELECT signature,count FROM signature_counts WHERE day=?', (today(),))
              if json.loads(s)[0] == ref]
    return streak_count(db, ref) >= SIGNATURE_BUDGET or any(c >= SIGNATURE_BUDGET for c in counts) or sum(counts) >= TASK_BUDGET


def clear_failure_budget(db, task_id):
    """Clear one task's failure budget: its durable streak and today's per-task signature
    counts. The person-release half: called by the Office requeue/answer paths and by
    release_person(). Creates its tables when missing so it is safe on minimal DBs."""
    db.execute('CREATE TABLE IF NOT EXISTS failure_streaks('
               'task_ref TEXT PRIMARY KEY, signature TEXT NOT NULL, count INTEGER NOT NULL)')
    db.execute('CREATE TABLE IF NOT EXISTS signature_counts('
               'signature TEXT NOT NULL, day TEXT NOT NULL, count INTEGER NOT NULL, '
               'PRIMARY KEY(signature, day))')
    row = db.execute('SELECT ref FROM tasks WHERE id=?', (task_id,)).fetchone()
    if row is None:
        return
    ref = row[0]
    db.execute('DELETE FROM failure_streaks WHERE task_ref=?', (ref,))
    day = today()
    for (sig,) in db.execute('SELECT signature FROM signature_counts WHERE day=?', (day,)).fetchall():
        try:
            sig_ref = json.loads(sig)[0]
        except (ValueError, IndexError, TypeError):
            continue
        if sig_ref == ref:
            db.execute('DELETE FROM signature_counts WHERE signature=? AND day=?', (sig, day))


def release_person(db, task_id, note=None):
    """An explicit person release (Office requeue/answer): clear the failure budget and
    requeue the task, in one transaction. A source edit alone never releases a spent
    budget (Dec 1 retry-spin fix, preserved); only a person release, or a
    probe showing the named cause is now fixed (escalate.probe_fix), does."""
    db.execute('BEGIN IMMEDIATE')
    try:
        clear_failure_budget(db, task_id)
        if note is None:
            db.execute("UPDATE tasks SET state='ready', attempts=0, options='[]', updated=? WHERE id=?",
                       (time.time(), task_id))
        else:
            db.execute("UPDATE tasks SET state='ready', attempts=0, options='[]', note=?, updated=? WHERE id=?",
                       (note, time.time(), task_id))
        db.commit()
    except BaseException:
        db.rollback()
        raise


def budget_released(db, task):
    """True when a person released this task's spent budget since it stopped: the Office
    requeue/answer path resets attempts to 0. Consumes the release by clearing the streak
    and today's counts, so the task can run again. A spent budget with attempts untouched
    is not released by a person; a probe-based fix release (escalate.probe_fix) clears
    the budget directly instead of going through here."""
    try:
        attempts = task['attempts']
    except (KeyError, IndexError, TypeError):
        return False
    if attempts != 0:
        return False
    if not budget_spent(db, task['ref']):
        return False
    clear_failure_budget(db, task['id'])
    return True


def accounted(db, attempt_id):
    return db.execute('SELECT 1 FROM attempt_accounting WHERE attempt_id=?', (attempt_id,)).fetchone() is not None


def comment_once(db, task_id, state, note):
    """True when (state, normalized note) differs from the last comment posted on this task: one comment
    per state change, never one per attempt."""
    key = json.dumps([state, normalize(note)])
    row = db.execute('SELECT key FROM state_comments WHERE task_id=?', (task_id,)).fetchone()
    if row and row[0] == key:
        return False
    db.execute('INSERT OR REPLACE INTO state_comments(task_id,key,posted) VALUES(?,?,?)', (task_id, key, time.time()))
    return True


def start_attempt(db, task_id, log_path, account='', pools=None):
    db.execute('BEGIN IMMEDIATE')
    try:
        claimed = db.execute("UPDATE tasks SET state='running', attempts=attempts+1, updated=? "
                             "WHERE id=? AND state='ready'", (time.time(), task_id))
        if not claimed.rowcount:
            db.rollback()
            return None
        from . import triage
        lane = triage.assign_lane(db, db.execute('SELECT * FROM tasks WHERE id=?', (task_id,)).fetchone(), pools)
        attempt_id = db.execute('INSERT INTO attempts(task_id,started,log_path,account,lane_id) VALUES(?,?,?,?,?)',
                                (task_id, time.time(), str(log_path), account, lane)).lastrowid
        db.commit()
        return attempt_id
    except BaseException:
        db.rollback()
        raise



def record_failure(db, ref, outcome, summary):
    """Count one failure against a task's budget without an attempt row: the durable
    failure-streak update factored out of end_attempt. A repeated identical signature
    extends the streak; a different one restarts it at 1. Returns the streak count.
    The per-day signature count is the caller's job (increment_signature), mirroring
    finish(), which records both halves of a failure."""
    sig = signature(ref, outcome, summary)
    db.execute('INSERT INTO failure_streaks VALUES(?,?,1) ON CONFLICT(task_ref) DO UPDATE SET '
               'count=CASE WHEN signature=excluded.signature THEN count+1 ELSE 1 END, signature=excluded.signature',
               (ref, sig))
    return streak_count(db, ref)


def end_attempt(db, attempt_id, outcome, summary, *, count_failure=True):
    prior = db.execute('SELECT ended FROM attempts WHERE id=?', (attempt_id,)).fetchone()
    db.execute('UPDATE attempts SET ended=?, outcome=?, summary=? WHERE id=?', (time.time(), outcome, summary[:2000], attempt_id))
    ref = db.execute('SELECT t.ref FROM tasks t JOIN attempts a ON a.task_id=t.id WHERE a.id=?',
                     (attempt_id,)).fetchone()
    if ref and outcome == 'done':
        db.execute('DELETE FROM failure_streaks WHERE task_ref=?', (ref[0],))
        db.execute('DELETE FROM root_cause_filings WHERE ref=?', (ref[0],))
    elif ref and count_failure and prior and prior['ended'] is None:
        record_failure(db, ref[0], outcome, summary)
    ATTEMPT_ENDED(db, attempt_id, outcome, summary)


def row(r):
    """The typed boundary: a DB row leaves this module as a plain dict (or None), never a sqlite3.Row."""
    return None if r is None else dict(r)


def task(db, task_id):
    return row(db.execute('SELECT * FROM tasks WHERE id=?', (task_id,)).fetchone())


def task_by_ref(db, ref):
    return row(db.execute('SELECT * FROM tasks WHERE ref=?', (ref,)).fetchone())


def last_attempt(db, task_id):
    return row(db.execute('SELECT * FROM attempts WHERE task_id=? ORDER BY id DESC LIMIT 1', (task_id,)).fetchone())


HARVEST_TRIES = 3


def enqueue_harvest(db, attempt_id, task_id, path, result_path, log_path, why='', ref=None):
    """Durable and idempotent: one job per attempt, whatever happens to the process that enqueued it. `ref` is
    the issue the attempt worked on: task ids are reused after a delete, so the job's identity is the ref."""
    db.execute('INSERT OR IGNORE INTO harvest_jobs(attempt_id,task_id,path,result_path,log_path,why,updated,ref) '
               'VALUES(?,?,?,?,?,?,?,?)', (attempt_id, task_id, str(path), str(result_path) if result_path else None,
                                           str(log_path), why, time.time(), ref))


PROMPT_REF = re.compile(r'^You own one task end to end: (\S+) ')


def attempt_ref(db, attempt_id):
    """The issue ref an attempt worked on, from durable evidence that is not a clock: the first line of the
    prompt.txt _start wrote into the attempt's workdir (or its spawn-retry workdir). None when absent."""
    a = db.execute('SELECT task_id, log_path FROM attempts WHERE id=?', (attempt_id,)).fetchone()
    if a is None or not a['log_path']:
        return None
    workdir = Path(a['log_path']).parent
    paths = [workdir / 'prompt.txt']
    try:
        paths += sorted(workdir.parent.glob(f"{a['task_id']}-*-{attempt_id}-retry/prompt.txt"))
    except OSError:
        pass
    for path in paths:
        try:
            with open(path) as f:
                m = PROMPT_REF.match(f.readline())
        except OSError:
            continue
        if m:
            return m.group(1)
    return None


def job_ref(db, job):
    """A harvest job's issue ref: the stored ref, else (legacy NULL-ref job) the attempt's own evidence."""
    return job.get('ref') or attempt_ref(db, job['attempt_id'])


def job_task(db, job):
    """The task row a harvest job belongs to, or None when it was deleted, its id now holds another issue, or
    (legacy NULL-ref job, close-watch round 4 B1) its identity cannot be proven from durable evidence. Wall-clock
    ordering is never identity: a task row is never acted on by id alone."""
    t = task(db, job['task_id'])
    ref = job_ref(db, job)
    if t is None or not ref:
        return None
    return t if t['ref'].lower() == ref.lower() else None


def pending_harvests(db):
    return [row(r) for r in db.execute("SELECT * FROM harvest_jobs WHERE status='pending' ORDER BY attempt_id")]


def harvest_done(db, attempt_id):
    db.execute("UPDATE harvest_jobs SET status='done', updated=? WHERE attempt_id=?", (time.time(), attempt_id))


def harvest_failed(db, attempt_id, error):
    """One more failed try; returns the try count. HARVEST_TRIES failures park the job as 'failed'."""
    db.execute("UPDATE harvest_jobs SET tries=tries+1, error=?, updated=?, "
               "status=CASE WHEN tries+1>=? THEN 'failed' ELSE status END WHERE attempt_id=?",
               (error[:2000], time.time(), HARVEST_TRIES, attempt_id))
    return db.execute('SELECT tries FROM harvest_jobs WHERE attempt_id=?', (attempt_id,)).fetchone()[0]
