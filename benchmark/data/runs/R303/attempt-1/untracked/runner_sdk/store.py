"""One SQLite file: tasks and attempts. WAL, short transactions."""
import json, os, sqlite3, subprocess, time
from pathlib import Path

HOME = Path(os.environ.get('RUNNER_HOME', Path.home() / 'Library/Application Support/runner'))
ATTEMPT_ENDED = lambda db, attempt_id, outcome, summary: None
SCHEMA = """
CREATE TABLE IF NOT EXISTS tasks(
  id INTEGER PRIMARY KEY, source TEXT NOT NULL, ref TEXT NOT NULL UNIQUE, title TEXT NOT NULL,
  body_hash TEXT NOT NULL, repo TEXT NOT NULL, state TEXT NOT NULL DEFAULT 'queued',
  attempts INTEGER NOT NULL DEFAULT 0, note TEXT NOT NULL DEFAULT '', updated REAL NOT NULL);
CREATE TABLE IF NOT EXISTS attempts(
  id INTEGER PRIMARY KEY, task_id INTEGER NOT NULL REFERENCES tasks(id), started REAL NOT NULL,
  ended REAL, outcome TEXT, log_path TEXT NOT NULL, summary TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS task_dependencies(
  ref TEXT NOT NULL, dependency_ref TEXT NOT NULL, PRIMARY KEY(ref, dependency_ref));
CREATE TABLE IF NOT EXISTS split_dependencies(
  ref TEXT NOT NULL, dependency_ref TEXT NOT NULL, PRIMARY KEY(ref, dependency_ref));
CREATE TABLE IF NOT EXISTS dropped_refs(
  ref TEXT PRIMARY KEY, reason TEXT NOT NULL, observed REAL NOT NULL);
"""
STATES = ('queued', 'running', 'done', 'blocked', 'hold', 'retired')  # blocked needs a person; hold waits on a thing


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
    if 'account' not in [c[1] for c in db.execute('PRAGMA table_info(attempts)')]:
        db.execute("ALTER TABLE attempts ADD COLUMN account TEXT NOT NULL DEFAULT ''")
    if 'options' not in [c[1] for c in db.execute('PRAGMA table_info(tasks)')]:
        db.execute("ALTER TABLE tasks ADD COLUMN options TEXT NOT NULL DEFAULT '[]'")  # blocker choices, JSON list
    if 'priority' not in [c[1] for c in db.execute('PRAGMA table_info(tasks)')]:  # runner/triage.py
        db.execute('ALTER TABLE tasks ADD COLUMN priority INTEGER NOT NULL DEFAULT 3')
        db.execute("ALTER TABLE tasks ADD COLUMN prio_reason TEXT NOT NULL DEFAULT ''")
        db.execute('ALTER TABLE tasks ADD COLUMN created REAL')
        db.execute('UPDATE tasks SET created=updated')
    if 'owner' not in [c[1] for c in db.execute('PRAGMA table_info(tasks)')]:  # who a blocked task waits on: aria or a workspace PEOPLE name
        db.execute("ALTER TABLE tasks ADD COLUMN owner TEXT NOT NULL DEFAULT 'aria'")
    if 'hold_dependencies' not in [c[1] for c in db.execute('PRAGMA table_info(tasks)')]:
        db.execute("ALTER TABLE tasks ADD COLUMN hold_dependencies TEXT NOT NULL DEFAULT ''")
    if 'hold_backoff' not in [c[1] for c in db.execute('PRAGMA table_info(tasks)')]:  # #1223 wake cooldown, JSON
        db.execute("ALTER TABLE tasks ADD COLUMN hold_backoff TEXT NOT NULL DEFAULT ''")
    if 'triage' not in [c[1] for c in db.execute('PRAGMA table_info(tasks)')]:  # runner/mode.py one-line record
        db.execute("ALTER TABLE tasks ADD COLUMN triage TEXT NOT NULL DEFAULT ''")
    if 'dependency_note' not in [c[1] for c in db.execute('PRAGMA table_info(tasks)')]:
        db.execute("ALTER TABLE tasks ADD COLUMN dependency_note TEXT NOT NULL DEFAULT ''")
    if 'split_parent' not in [c[1] for c in db.execute('PRAGMA table_info(tasks)')]:
        db.execute("ALTER TABLE tasks ADD COLUMN split_parent INTEGER NOT NULL DEFAULT 0")
    return db


def replace_dropped(db, dropped):
    """Keep the latest complete GitHub intake result; a failed fetch leaves it intact."""
    now = time.time()
    db.execute('BEGIN')
    try:
        db.executemany('INSERT INTO dropped_refs(ref,reason,observed) VALUES(?,?,?) '
                       'ON CONFLICT(ref) DO UPDATE SET reason=excluded.reason, observed=excluded.observed',
                       ((ref, reason, now) for ref, reason in dropped.items()))
        db.execute('DELETE FROM dropped_refs WHERE observed < ?', (now,))
        db.execute('COMMIT')
    except Exception:
        db.execute('ROLLBACK')
        raise


def upsert(db, source, ref, title, body_hash, repo, state='queued', note='', size=0, reopened_at=0, options=None):
    """Create once per source item; requeue when the source changed, or when a done/retired task's
    source was reopened after the task last moved. Returns 'new'|'changed'|'reopened'|None.
    options: blocker choices to store; None leaves the stored options untouched (a normal
    task's lane-set options survive a body change)."""
    row = db.execute('SELECT id, body_hash, state, updated, hold_dependencies FROM tasks WHERE ref=?', (ref,)).fetchone()
    now = time.time()
    if row is None:
        db.execute('INSERT INTO tasks(source,ref,title,body_hash,repo,state,note,size,updated,created,options) '
                   'VALUES(?,?,?,?,?,?,?,?,?,?,?)',
                   (source, ref, title, body_hash, repo, state, note, size, now, now, json.dumps(options or [])))
        return 'new'
    if row['body_hash'] == body_hash:
        if row['state'] in ('done', 'retired') and reopened_at > (row['updated'] or 0):
            db.execute('UPDATE tasks SET title=?, state=?, attempts=0, note=?, size=?, updated=? WHERE id=?',
                       (title, state, note or 'reopened at source', size, now, row['id']))
            if options is not None:
                db.execute('UPDATE tasks SET options=? WHERE id=?', (json.dumps(options), row['id']))
            return 'reopened'
        return None
    if row['state'] == 'hold' and row['hold_dependencies'] not in ('', '{}'):
        # A dependency hold is released by its dependency, never by edits to its own brief/labels.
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


def retire_missing(db, source, open_refs):
    """A task whose source item is no longer open (closed or deleted) is retired; its agent is stopped by the loop."""
    rows = db.execute("SELECT id, ref FROM tasks WHERE source=? AND state IN ('queued','running','blocked','hold')", (source,)).fetchall()
    gone = [r['id'] for r in rows if r['ref'] not in open_refs]
    for tid in gone:
        db.execute("UPDATE tasks SET state='retired', note='source closed or deleted', updated=? WHERE id=?", (time.time(), tid))
    return len(gone)


def set_state(db, task_id, state, note=None):
    assert state in STATES
    if note is None:
        db.execute('UPDATE tasks SET state=?, updated=? WHERE id=?', (state, time.time(), task_id))
    else:
        db.execute('UPDATE tasks SET state=?, note=?, updated=? WHERE id=?', (state, note, time.time(), task_id))


def start_attempt(db, task_id, log_path, account=''):
    db.execute("UPDATE tasks SET state='running', attempts=attempts+1, updated=? WHERE id=?", (time.time(), task_id))
    return db.execute('INSERT INTO attempts(task_id,started,log_path,account) VALUES(?,?,?,?)',
                      (task_id, time.time(), str(log_path), account)).lastrowid


def end_attempt(db, attempt_id, outcome, summary):
    db.execute('UPDATE attempts SET ended=?, outcome=?, summary=? WHERE id=?', (time.time(), outcome, summary[:2000], attempt_id))
    ATTEMPT_ENDED(db, attempt_id, outcome, summary)


def task(db, task_id):
    return db.execute('SELECT * FROM tasks WHERE id=?', (task_id,)).fetchone()


def last_attempt(db, task_id):
    return db.execute('SELECT * FROM attempts WHERE task_id=? ORDER BY id DESC LIMIT 1', (task_id,)).fetchone()
