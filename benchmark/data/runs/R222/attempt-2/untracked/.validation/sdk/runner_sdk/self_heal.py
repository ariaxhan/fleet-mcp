"""Self-heal: a broken dependency gets a repair task instead of stalling its dependents.

Aria, Dec 9 2026 (voice call): "If something is broken, the runner fixes it. It does not just sit around
being held back by some kind of health check. A down dependency must never stall the whole queue."

dependencies.refresh() blocks a task while any dependency is not done, and the ladder only waits or parks the
dependent: nothing ever repaired the dependency itself. This module closes that gap, nothing more:

1. Trigger: a tick left a worker free and some ready/waiting task is DAG-blocked.
2. Find the root blocker: walk the unmet dependencies of the earliest-deadline blocked task to a dependency with
   no unmet dependencies of its own that is broken (needs-human, or failed attempts >= 2).
3. Classify: fixable only when its failure text names a service / health / infra problem AND nothing marks it as a
   person's decision (emergency, ladder step 11/12, human/paid/trusted-host Who, Tim/Jihyun/Caleb, runner:off,
   Aria's hold). In doubt: not fixable, the ladder keeps it.
4. Dedupe: no filing when the dependency is running, an open task already repairs it (self-heal, root cause,
   watchdog-fix or fix title naming it), or this module filed for it in the last 24h; the GitHub create also goes
   through intake.file_once.
5. File one canonical vaults.issue/v1 repair issue (Who=lane, 1h deadline) in the runner's own repo, so it never
   lands in a client repo. Intake picks it up like any other issue; when its lane fixes the cause, the dependency's
   own retry succeeds and refresh() releases the dependents. No special-casing, no DB task insert.
"""
import re, sys, time

REPO = 'ariaxhan/nexus-office'  # runner infra lives here; client repos never receive runner repair issues
EVERY_S = 600  # one scan per 10 min
WINDOW_S = 24 * 3600
DEADLINE_S = 3600
TITLE = 'Self-heal: repair broken dependency {dep}'
_last = {'at': 0.0}

FIXABLE = re.compile(
    r'health|doctor|self[- ]test|service|daemon|launchd|ollama|\bdown\b|unreachable|connection|refused|'
    r'time[sd]? ?out|routing|workspace|discovery|mount|disk|no space|permission denied|crash|no result json|'
    r'exit(?:ed)? \(?(?:code )?[1-9]|harvest error|stall|infra|machine|enoent|not found|failed to (?:start|launch)',
    re.I)
PERSON = re.compile(r'ladder step 1[12]|runner:off|a person turned|\bpaid\b|spend|aria[- ]only|'
                    r'\b(?:tim|jihyun|caleb)\b', re.I)

# A lane cannot repair these: filing one only parks a second task (Dec 9 2026: all 4 first filings, #1584-#1587, parked
# in waiting because the lane could not reach trusted-host state, protected runner/ paths, SSH or credentials).
NOT_LANE = re.compile(r'trusted[- ]host|protected paths|owner publication|cannot (?:access|read)|\bssh\b|credential|'
                      r'keychain|authenticated (?:storage|access)', re.I)


def ensure(db):
    db.execute('CREATE TABLE IF NOT EXISTS self_heal_filings(dependency_ref TEXT PRIMARY KEY, '
               'filed_ref TEXT NOT NULL, filed_at REAL NOT NULL)')


def _unmet(db, ref):
    return [(d, s) for d, s in db.execute(
        "SELECT e.dependency_ref, t.state FROM (SELECT dependency_ref FROM task_dependencies WHERE ref=? "
        "UNION SELECT dependency_ref FROM split_dependencies WHERE ref=?) e "
        "JOIN tasks t ON lower(t.ref)=e.dependency_ref WHERE t.state!='done'", (ref.lower(), ref.lower()))]


def _failure_text(db, row):
    last = db.execute("SELECT outcome, summary FROM attempts WHERE task_id=? AND ended IS NOT NULL "
                      "ORDER BY id DESC LIMIT 1", (row['id'],)).fetchone()
    return ' '.join(x for x in (row['note'] or '', last and last['outcome'] or '', last and last['summary'] or '') if x)


def classify(db, row):
    """(fixable, reason) for one dependency row."""
    from . import escalate
    if row['state'] == 'running':
        return False, 'running: a repair is in flight'
    broken = row['state'] == 'needs-human' or (row['state'] in ('ready', 'waiting') and (row['attempts'] or 0) >= 2)
    if not broken:
        return False, f"not broken ({row['state']}, {row['attempts']} attempts)"
    text = _failure_text(db, row)
    who = (escalate.map_who(row['who'] or '') or (row['who'] or '')).lower()
    if who in ('human', 'paid', 'trusted-host'):
        return False, f'Who is {who}: a person decision'
    if (row['owner'] or 'user') in escalate.OTHERS:
        return False, f"owned by {row['owner']}"
    emergency = escalate.classify_emergency(f"{row['title']}\n{text}")
    if emergency:
        return False, f'emergency: {emergency}'
    if PERSON.search(text) or escalate.HOLD_BY_ARIA.search(text):
        return False, 'person decision or hold'
    if NOT_LANE.search(text):
        return False, f'not lane-fixable ({NOT_LANE.search(text).group(0)}): needs host or owner access'
    match = FIXABLE.search(text)
    if not match:
        return False, 'no service/health/infra failure named'
    return True, f'infra failure ({match.group(0)}): {text[:300]}'


def root_blockers(db, ref, seen=None):
    """Leaf unmet dependencies (no unmet dependencies of their own) under ref, depth first."""
    seen = set() if seen is None else seen
    out = []
    for dep, _state in _unmet(db, ref):
        if dep in seen:
            continue
        seen.add(dep)
        below = root_blockers(db, dep, seen)
        out += below if _unmet(db, dep) else [dep]
    return out


def in_flight(db, dep, now):
    """The existing repair for dep (a ref or reason), or None."""
    ensure(db)
    row = db.execute('SELECT filed_ref, filed_at FROM self_heal_filings WHERE dependency_ref=?', (dep,)).fetchone()
    if row and now - row['filed_at'] < WINDOW_S:
        return f"self-heal filed {row['filed_ref']} {round((now - row['filed_at']) / 60)} min ago"
    for r in db.execute("SELECT ref, title FROM tasks WHERE state!='done' AND lower(ref)!=?", (dep,)):
        title = (r['title'] or '').lower()
        if dep in title and re.search(r'self-heal|root cause|watchdog-fix|repair|\bfix\b|restore', title):
            return f"open task {r['ref']}: {r['title'][:120]}"
    return None


def render(title, do, done, requests, locator, prior, deadline, constraints=()):
    """One canonical vaults.issue/v1 repair contract (Who=lane) for REPO; raises unless intake would run it."""
    from . import intake, loop
    gui = 'no - self-heal repair runs in a headless lane; no keychain or screen needed'
    record = {'schema': 'vaults.issue/v1', 'title': title, 'owner': loop.OWNER, 'goal': do,
              'source_record': {'layer': 1, 'requests': requests},
              'instruction': {'layer': 2, 'note': 'Runner self-heal interpretation of the failure.',
                              'do_what': do, 'done_when': done, 'who_can_do_it': 'lane', 'deadline': deadline,
                              'non_goals': ['Do not do dependent tasks\' work.',
                                            'Do not mark the broken thing fixed without fixing its cause.'],
                              'key_files': [], 'constraints': ['Preserve task and attempt evidence.', *constraints],
                              'prior_work': [prior], 'route': REPO,
                              'simplify': 'Fix the cause with the smallest complete change.',
                              'example': 'After the fix, the failing check passes on its next run.',
                              'known_failure_modes': ['Retrying without fixing the cause repeats the failure.'],
                              'needs_gui_session': gui},
              'interpretation': 'A broken dependency stalls the work on it; repairing it unblocks that work.',
              'artifacts': [], 'evidence': [locator], 'dependencies': [], 'deadline': deadline,
              'acceptance': [{'text': done, 'done': False}],
              'never_contains': ['Secrets, credentials, or invented user requests.']}
    loop.validate_root_cause(record)
    text = intake.canonical_body(record, requests,
                                 [('Do what', do), ('Done when', done), ('Who can do it', 'lane'),
                                  ('Needs GUI session', gui), ('Deadline', deadline)])
    state, note = intake.classify(title, text, [], REPO)
    if state != 'ready':
        raise ValueError(f'rendered self-heal contract is {state}: {note}')
    return title, text


def body(dep, row, reason, dependents, deadline):
    do = (f'Fix the service, health check or infrastructure failure that keeps {dep} from finishing, '
          f'so its own next attempt succeeds and the {len(dependents)} task(s) waiting on it run.')
    done = f'{dep} reaches done in the runner, and its dependents are no longer blocked on it.'
    locator = f"runner task {row['id']} for {dep}"
    return render(TITLE.format(dep=dep), do, done,
                  [{'text': reason, 'source': locator + ': failure note and last attempt'},
                   {'text': 'Blocked dependents: ' + ', '.join(dependents[:20]),
                    'source': 'runner dependency graph (task_dependencies)'}],
                  locator, f'{dep} is {row["state"]} after {row["attempts"]} attempts.', deadline)


TEST_LIVE_OK = False  # a test that mocks the GitHub call may set this to exercise the live path


def is_live_db(db):
    """True when db is the runner's own ledger (store.HOME/runner.sqlite), not a scratch copy."""
    from pathlib import Path
    from . import store
    import sys
    if 'unittest' in sys.modules and not TEST_LIVE_OK:  # a test run never files: tests point store.HOME at a temp dir, which made the temp
        return False               # ledger 'live' and filed x/y#1 repairs to GitHub (nexus-office#1796.., Dec 12 2026)
    try:
        name = next((r[2] for r in db.execute('PRAGMA database_list') if r[1] == 'main'), '')
        return bool(name) and Path(name).resolve() == (Path(store.HOME) / 'runner.sqlite').resolve()
    except Exception:  # noqa: BLE001 - unknown means not live
        return False


def file_repair(db, key, make, file=None, now=None, log=print):
    """File make(deadline) -> (title, body) once per WINDOW_S for key (a dependency ref or 'infra:<name>').
    Returns the filed ref, or None when deduped or the filing failed (logged; retried next pass)."""
    from datetime import datetime, timedelta, timezone
    from . import pipeline
    now = time.time() if now is None else now
    existing = in_flight(db, key, now)
    if existing:
        log(f'self-heal: {key} already has a repair ({existing}); not filing a duplicate')
        return None
    if file is None and not is_live_db(db):
        # A scratch ledger (a test, a lane's confined copy) never files to production GitHub: nexus-office#1682 and
        # six siblings were a test fixture's 'o/r#1 ... abc1234' self-test failure filed as real repair issues.
        log(f'self-heal: {key} repair not filed: ledger is not the live runner database')
        return None
    deadline = (datetime.fromtimestamp(now, timezone.utc) + timedelta(seconds=DEADLINE_S)).isoformat()
    try:
        title, text = make(deadline)
        filer = file or (lambda t, b: pipeline.file({'repo': REPO}, {'title': t}, {'source': 'runner', 'ref': key},
                                                    render=lambda e, i: b, db=db))
        filed = filer(title, text)
    except Exception as error:  # noqa: BLE001 - a failed filing never wedges the tick; retried next pass
        log(f'self-heal: repair for {key} not filed: {error}')
        return None
    db.execute('INSERT OR REPLACE INTO self_heal_filings(dependency_ref, filed_ref, filed_at) VALUES(?,?,?)',
               (key, str(filed), now))
    db.commit()
    return filed


def scan(db, now=None):
    """[(dependency_ref, fixable, reason, dependents)] for every root blocker, earliest dependent deadline first."""
    seen, out = {}, []
    blocked = db.execute("SELECT ref FROM tasks WHERE state IN ('ready','waiting') AND dependency_note!='' "
                         "ORDER BY coalesce(nullif(deadline,0), 1e18), id").fetchall()
    for (ref,) in blocked:
        for dep in root_blockers(db, ref):
            if dep in seen:
                seen[dep].append(ref)
                continue
            seen[dep] = [ref]
            row = db.execute('SELECT * FROM tasks WHERE lower(ref)=?', (dep,)).fetchone()
            fixable, reason = classify(db, row)
            out.append((dep, fixable, reason, seen[dep]))
    return out


def run(db, file=None, now=None, log=print):
    """One self-heal pass. Files at most one repair issue; returns its ref, or None."""
    now = time.time() if now is None else now
    ensure(db)
    for dep, fixable, reason, dependents in scan(db, now):
        if not fixable:
            continue
        if in_flight(db, dep, now):
            log(f'self-heal: {dep} already has a repair ({in_flight(db, dep, now)}); not filing a duplicate')
            continue
        row = db.execute('SELECT * FROM tasks WHERE lower(ref)=?', (dep,)).fetchone()
        filed = file_repair(db, dep, lambda d: body(dep, row, reason, dependents, d), file, now, log)
        if filed:
            log(f'self-heal: filed {filed} to repair {dep} ({len(dependents)} dependent(s)): {reason[:160]}')
        return filed
    return None


def maybe_run(db, free_after_pick, now=None, log=print):
    """Tick hook: only when a worker is still free, at most once per EVERY_S. Never raises."""
    now = time.time() if now is None else now
    if free_after_pick <= 0 or now - _last['at'] < EVERY_S:
        return None
    _last['at'] = now
    try:
        return run(db, now=now, log=log)
    except Exception as error:  # noqa: BLE001 - self-heal is an add-on, never a blocker
        print(f'self-heal failed: {error}', file=sys.stderr, flush=True)
        return None


# No status-only holds (Aria, Dec 12 2026 15:47 PT: "we need more mechanisms", "i dont trust it"; 15:49 PT: "the idea
# the concept of something being held or blocked is no longer an acceptable status. ever"). Entering waiting or
# needs-human requires (a) a fix already in flight, (b) a fix filed now, or (c) a hold only Aria can lift.
FILER = None  # filer override (tests); None = production pipeline.file on the live ledger only
ESCALATE_AFTER_S = 1800  # a hold older than this gets a new fix attempt on a different lane, once per window
RATE_CAP = (5, 600)  # at most 5 unblock filings per 10 min: a backlog of old holds never floods GitHub at once
_FIX_TAG = re.compile(r'\s*\[fix: [^\]]*\]')
# Other-person waits (ladder step 12: Tim/Jihyun/Caleb resolve it) are not lane-fixable either.
OTHER_PERSON = re.compile(r'ladder step 1[12]|runner:off', re.I)


def aria_only(db, row, note):
    """The Aria-only (or explicitly person-owned) reason this hold is legitimate, or None."""
    from . import escalate
    text = f"{row['title'] or ''}\n{note or ''}"
    match = OTHER_PERSON.search(text)
    if match:
        return match.group(0)
    try:
        labels = (db.execute('SELECT labels FROM tasks WHERE id=?', (row['id'],)).fetchone() or [''])[0] or ''
    except Exception:  # noqa: BLE001 - no labels column on older ledgers
        labels = ''
    if 'runner:off' in labels:
        return 'runner:off'
    return escalate.classify_emergency(text)


def fix_for(db, row, now):
    """The fix already in flight for this task (a repair lane, its own running attempt, a live dependency), or None."""
    ref = (row['ref'] or '').lower()
    found = in_flight(db, f'unblock:{ref}', now) or in_flight(db, ref, now)
    if found:
        return found
    if db.execute('SELECT 1 FROM attempts WHERE task_id=? AND ended IS NULL', (row['id'],)).fetchone():
        return 'own attempt running'
    for dep, state in _unmet(db, ref):
        if state in ('ready', 'running'):
            return f'dependency {dep} is {state}'
    return None


def _rate_capped(db, now):
    ensure(db)
    n, window = RATE_CAP
    return db.execute("SELECT count(*) FROM self_heal_filings WHERE dependency_ref LIKE 'unblock:%' AND filed_at>?",
                      (now - window,)).fetchone()[0] >= n


def _file_unblock(db, row, key, blocker, now, extra=()):
    ref = row['ref']
    if _rate_capped(db, now):
        return None
    do = (f'Remove the blocker that keeps {ref} from running ({(blocker or "").strip()[:300]}): fix its cause '
          f'or apply a fallback, so {ref} proceeds on its next attempt.')
    done = f'{ref} is no longer blocked by this cause and runs to done.'
    locator = f"runner task {row['id']} for {ref}: state {row['state']}"
    return file_repair(db, key, lambda d: render(
        f'Self-heal: unblock {ref}' + (f' (escalation {key.rsplit(":", 1)[-1]})' if ':escalate:' in key else ''),
        do + ''.join(' ' + c for c in extra), done,
        [{'text': (blocker or '').strip()[:500] or 'held with no fix in flight', 'source': locator}],
        locator, f'{ref} entered a hold with no fix in flight.', d, extra), FILER, now)


def require_fix(db, task_id, state, note, now=None):
    """The note to store for a task entering waiting/needs-human: never a status-only hold."""
    if state not in ('waiting', 'needs-human'):
        return note
    now = time.time() if now is None else now
    row = db.execute('SELECT * FROM tasks WHERE id=?', (task_id,)).fetchone()
    if row is None:
        return note
    # An Aria-only hold, a repair task, or a fix already in flight leaves the note as given (other code reads it);
    # only a hold that had no fix gets the linked fix recorded in its note.
    base = _FIX_TAG.sub('', note if note is not None else (row['note'] or '')).rstrip()
    if aria_only(db, row, base) or (row['title'] or '').lower().startswith('self-heal'):
        return note
    ours = in_flight(db, f"unblock:{row['ref'].lower()}", now)
    if ours:
        return f'{base} [fix: unblock {ours}]'
    if fix_for(db, row, now):
        return note
    if FILER is None and not is_live_db(db):
        return note  # a scratch ledger never files (nexus-office#1682) and so has nothing to link
    filed = _file_unblock(db, row, f"unblock:{row['ref'].lower()}", base, now)
    found = (f'unblock dispatched {filed}' if filed else
             'unblock filing deferred (rate cap or filing error); blocker-age alarm retries')
    return f'{base} [fix: {found}]'


def held_since(db, row):
    r = db.execute('SELECT max(timestamp) FROM state_history WHERE task=? AND to_state=?',
                   (row['ref'], row['state'])).fetchone()
    return (r and r[0]) or row['updated']


def _fix_moving(db, ref, now):
    """An unblock fix for ref filed under ESCALATE_AFTER_S ago, or one queued/running now: escalating again would only
    spam issues (Dec 12 2026 first live pass filed one per 30-min window per task). A fix that finished or stalled
    while the task is still held does not count, so the alarm escalates past it."""
    recent = db.execute("SELECT 1 FROM self_heal_filings WHERE dependency_ref LIKE ? AND ? - filed_at < ?",
                        (f"unblock:{ref.lower()}%", now, ESCALATE_AFTER_S)).fetchone()
    if recent:
        return True
    return db.execute("SELECT 1 FROM tasks WHERE state IN ('ready','running') AND lower(title) LIKE ?",
                      (f"self-heal: unblock {ref.lower()}%",)).fetchone() is not None


def escalate_stale(db, now=None, log=print):
    """Blocker-age alarm: a non-Aria hold older than ESCALATE_AFTER_S gets a new fix attempt, keyed per 30-min window,
    required to run on a different lane/model/host than the last attempt. Returns the filed refs."""
    now = time.time() if now is None else now
    ensure(db)
    out = []
    for row in db.execute("SELECT * FROM tasks WHERE state IN ('waiting','needs-human') ORDER BY updated").fetchall():
        age = now - held_since(db, row)
        if age <= ESCALATE_AFTER_S or aria_only(db, row, row['note']) or \
                (row['title'] or '').lower().startswith('self-heal'):
            continue
        key = f"unblock:{row['ref'].lower()}:escalate:{int(age // ESCALATE_AFTER_S)}"
        if in_flight(db, key, now) or _fix_moving(db, row['ref'], now):
            continue
        last = db.execute("SELECT account, lane_id FROM attempts WHERE task_id=? ORDER BY id DESC LIMIT 1",
                          (row['id'],)).fetchone()
        prior = (f"account {last['account'] or 'unknown'}, lane {last['lane_id'] or 'unknown'}" if last
                 else 'no attempt on record')
        lastfix = db.execute("SELECT filed_ref FROM self_heal_filings WHERE dependency_ref LIKE ? "
                             "ORDER BY filed_at DESC LIMIT 1", (f"unblock:{row['ref'].lower()}%",)).fetchone()
        extra = (f'Different lane required: run on a different lane, model and host than the last attempt '
                 f'({prior}; last fix {lastfix[0] if lastfix else "none"}). Held {round(age / 60)} min.',)
        filed = _file_unblock(db, row, key, _FIX_TAG.sub('', row['note'] or ''), now, extra)
        if filed:
            log(f'blocker-age alarm: {row["ref"]} held {round(age / 60)} min; escalation {filed}')
            out.append(filed)
    return out
