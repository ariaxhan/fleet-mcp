"""Which Ready tasks start, in what order, on which lanes.

Ready tasks run by tier, then earliest deadline first (Aria, Dec 10 2026 18:34 PT: "TBS work prioritized, plus
anything that keeps the runner itself from being broken. Those two outrank everything else in the queue, regardless
of deadline. Implement as queue policy."). Tier 1 = TBS work or runner self-preservation work (tier() below); tier 2 =
everything else. Within a tier a short deadline is how urgency is expressed; there is no preemption of running lanes
and no human-set priority flag. config "reserved" = worker slots held for TBS: other work never fills them. A Ready task with no deadline is an
intake defect whose deadline the ladder derives (step 6, repo cadence default), never a park: it stays Ready.
A lane group with backlog may borrow up to BORROW idle lanes. One lane per lesson key.
One repo never gets more than MAX_PER_REPO lanes at once, and the cap is never borrowed past.
"""
import re
import time

BORROW = 2  # extra lanes a group with backlog may take when they would otherwise idle
MAX_PER_REPO = 4  # Aria, Dec 8 2026 22:31 PT: one repo never gets more than 4 lanes at once. Hard cap: it
# is never borrowed past (unlike the lane-group caps), so with delete-on-end the live attempt copies per
# repo cannot exceed 4 either. Was 12 (from workers: 12) until she changed it.
# Ask-only repos: questions for the owner, never executable work. There is no
# checkout for a lane to work in; the owner answers in Office or on the issue.
# pick() never returns these, so an answered ask can never reach a lane.
ASK_ONLY_REPOS = ()
STARVE_S = 3600  # earliest-deadline ready task waiting this long with a worker idle: alert once, take it next past the caps
ESCALATE_S = 4 * 3600  # this long: escalate with the reason it is not running
STARVED = {}  # task id -> 'alerted' | 'escalated'; one alert per level per runner process

NO_DEADLINE_NOTE = ('no deadline: the issue has no deadline. Add a deadline (a date/time it is due, set a bit '
                    'earlier than the real due date) and the runner will pick it up.')


def escalate_missing_deadline(db, comment=None, task_id=None):
    """Ready tasks with no deadline: ladder step 6 derives one (repo cadence
    default, 48h) and the task stays Ready and pickable, never parked.
    Returns how many had a deadline derived. The NO_DEADLINE_NOTE state is
    kept only for rows already parked under it: they are derived and
    released back to Ready by the same rule."""
    from . import escalate, intake, store
    rows = db.execute("SELECT id,ref,source,state FROM tasks WHERE (state='ready' OR (state=? AND note=?)) "
                      "AND (deadline IS NULL OR deadline=0) AND (? IS NULL OR id=?)",
                      (store.NEEDS_PERSON, NO_DEADLINE_NOTE, task_id, task_id)).fetchall()
    derived = 0
    for r in rows:
        epoch, source = escalate.derive_deadline('')
        db.execute('UPDATE tasks SET deadline=? WHERE id=?', (epoch, r['id']))
        if r['state'] == store.NEEDS_PERSON:
            store.set_state(db, r['id'], 'ready', f'deadline derived ({source}); was: {NO_DEADLINE_NOTE}')
        escalate.record_step(db, r['ref'], 6, 'done', f'Deadline derived ({source})')
        derived += 1
    return derived


# Runner self-preservation work: anything that keeps the runner from being broken (spawn, stall, wakeup, budget,
# failure handling, queue policy, self-heal, self-test). Every task in the runner's own source repo, plus a task in
# the runner's host repo (nexus-office holds runner/) whose title names the runner or one of its mechanisms.
RUNNER_REPOS = ('ariaxhan/runner-sdk',)
RUNNER_HOST_REPOS = ('ariaxhan/nexus-office',)
RUNNER_TITLE = re.compile(r'\brunner\b|self-heal|self-test|\bstall|\bwake ?ups?\b|failure budget|\bspawn|'
                          r'queue polic|lane caps?\b|\bstarv', re.I)


def is_tbs(row):
    """TBS work: the task's repo is in the tbs workspace (every Thinking-Brain-School/* repo: tbs, tbs-www,
    tbs-curriculum, thinking-brain-school, ...), whatever its source (github, hygiene, drip-check)."""
    from . import workspace
    return workspace.group(row['repo']) == 'tbs'


def is_runner(row):
    repo = (row['repo'] or '').lower()
    title = row['title'] if 'title' in row.keys() else ''
    return repo in RUNNER_REPOS or (repo in RUNNER_HOST_REPOS and bool(RUNNER_TITLE.search(title or '')))


def tier(row):
    """1 = TBS, 2 = runner self-preservation (both outrank everything regardless of deadline), 3 = everything else.
    TBS first, runner-health second (deadlines brief, Dec 11 2026 13:27 PT)."""
    return 1 if is_tbs(row) else 2 if is_runner(row) else 3


# Hotfix: a TBS task whose title says something is broken (Aria, Dec 10 2026 18:56 PT: "One of the five is ALWAYS
# reserved for hotfixes: when there is a bug, it goes immediately, it does not wait for anything else"). Tasks carry no
# labels, so the title is the record: an explicit hotfix/bug/broken word, or the TBS live-broken phrases (.nexus P0).
HOTFIX_TITLE = re.compile(r'\bhot ?fix|\bbugs?\b|\bbroken\b|\bregress|\boutage\b|\bP0\b|\bcrash|\b5\d\d error|'
                          r'undripped|not dripp|visible to families|families (see|saw|can)|parent (report|says|email)', re.I)


def is_hotfix(row):
    title = row['title'] if 'title' in row.keys() else ''
    return is_tbs(row) and bool(HOTFIX_TITLE.search(title or ''))


def order(row):
    """Hotfix first, then tier, then earliest deadline; id breaks ties. A row with no deadline never reaches here."""
    return (0 if is_hotfix(row) else tier(row), row['deadline'] or float('inf'), row['id'])


# Lane allocation (Aria, Dec 10 2026 18:56 PT, REVISED, the 12 workers): "TBS: 5 lanes. One of the five is ALWAYS
# reserved for hotfixes ... Personal / fleet: 5 lanes. The flexible lane and the separate personal lane fold into this
# group. Runner-health: 2 lanes. That is all twelve." config "allocation" = {hotfix, tbs, runner, fleet}; config
# "reserved" is the TBS hold seat inside the TBS 5 (b0b87b2), so TBS = hotfix + tbs + reserved. Personal repos share
# the fleet pool. Each class fills only its own pools; nothing borrows across groups.
POOLS_FOR = {'hotfix': ('hotfix', 'tbs', 'reserved'), 'tbs': ('tbs', 'reserved'),
             'watchdog': ('watchdog', 'runner'), 'runner': ('runner',), 'fleet': ('fleet',), 'personal': ('fleet',)}

# Watchdog lane (Aria, Dec 10 2026 22:40 PT: "let's make sure there's like a separate lane for watchdog issues, like
# it's always processed, like this one lane devoted to that."). A non-TBS task whose title carries the
# [watchdog-fix:...] marker (throughput, job-audit and hygiene watches file it) is class 'watchdog': it takes the
# WATCH lane first, then a HEALTH lane; the WATCH lane takes nothing else. A task a marked task waits on
# (task_dependencies, transitively: the fix issues an alert names) is watchdog work too. Config allocation "watchdog".
WATCHDOG_MARK = '[watchdog-fix:'
WATCHDOG_DEPS = set()  # lowercased refs a marked task waits on; refreshed by watchdog_refresh() each pick


def watchdog_refresh(db):
    WATCHDOG_DEPS.clear()
    WATCHDOG_DEPS.update(r[0] for r in db.execute(
        "WITH RECURSIVE w(ref) AS (SELECT lower(ref) FROM tasks WHERE state!='done' AND instr(lower(title), ?) "
        "UNION SELECT lower(d.dependency_ref) FROM task_dependencies d JOIN w ON lower(d.ref)=w.ref) "
        "SELECT ref FROM w", (WATCHDOG_MARK,)))


def is_watchdog(row):
    title = row['title'] if 'title' in row.keys() else ''
    ref = row['ref'] if 'ref' in row.keys() else ''
    return WATCHDOG_MARK in (title or '').lower() or (ref or '').lower() in WATCHDOG_DEPS


def lane_class(row):
    """hotfix / tbs (workspace tbs) / runner (is_runner) / personal (repo in no workspace) / fleet (every other
    registered workspace: fleet, kernel, nexus, tradition, vaults, ...)."""
    from . import workspace
    if is_tbs(row):
        return 'hotfix' if is_hotfix(row) else 'tbs'
    if is_watchdog(row):
        return 'watchdog'
    if is_runner(row):
        return 'runner'
    return 'personal' if workspace.group(row['repo']) == 'personal' else 'fleet'


def allocation(cfg):
    """{pool: lanes} from config, or None when config names no allocation (then group caps + borrow apply)."""
    alloc = cfg.get('allocation')
    if not alloc:
        return None
    out = {k: int(alloc.get(k, 0)) for k in ('hotfix', 'tbs', 'runner', 'fleet', 'watchdog')}
    out['reserved'] = int(cfg.get('reserved', 0))
    return out


# Lane IDs (Aria, Dec 10 2026 19:28 PT: every lane gets an ID; a running task shows which lane runs it). One ID per
# worker slot, numbered inside its group in seat() order: TBS-1 the hotfix seat, then the tbs pool, then the TBS hold
# seat; FLEET-n; HEALTH-n (runner). An attempt keeps its ID in attempts.lane_id, so an adopted lane keeps it across a
# runner restart and a freed ID is reused by the next task of that class.
LANE_GROUPS = (('TBS', ('hotfix', 'tbs', 'reserved')), ('WATCH', ('watchdog',)), ('FLEET', ('fleet',)),
               ('HEALTH', ('runner',)))
DEFAULT_POOLS = {'hotfix': 1, 'tbs': 3, 'reserved': 1, 'watchdog': 1, 'fleet': 4, 'runner': 2}


def lane_ids(pools=None):
    """{pool: [lane ids]} for the configured allocation (802f3eb split when config names none)."""
    pools = pools or DEFAULT_POOLS
    out = {}
    for prefix, members in LANE_GROUPS:
        n = 0
        for pool in members:
            out[pool] = [f'{prefix}-{n + i + 1}' for i in range(int(pools.get(pool, 0)))]
            n += int(pools.get(pool, 0))
    return out


def taken_lanes(db):
    return {r[0] for r in db.execute("SELECT lane_id FROM attempts WHERE ended IS NULL AND lane_id!=''")}


def lane_pool(lane, pools=None):
    return next((p for p, ids in lane_ids(pools).items() if lane in ids), None)


def lane_allowed(row, lane, pools=None):
    """A lane takes only its own class: TBS-1 only a hotfix, TBS-n only TBS, HEALTH-n only runner work, FLEET-n
    fleet and personal. So a pin can never put a non-TBS task on a TBS lane or ahead of TBS work."""
    pool = lane_pool(lane, pools)
    return pool is not None and pool in POOLS_FOR[lane_class(row)]


def allowed_lanes(row, pools=None):
    ids = lane_ids(pools)
    return [lane for pool in POOLS_FOR[lane_class(row)] for lane in ids.get(pool, ())]


def pins(db):
    """{task id: (lane id, rank)} for every pinned task."""
    return {r[0]: (r[1], r[2]) for r in db.execute('SELECT task_id, lane_id, rank FROM task_lanes')}


def pinned_ready_lanes(db, exclude=None):
    """Lanes a Ready pinned task is waiting for: an unpinned task never takes one of these."""
    return {r[0] for r in db.execute("SELECT p.lane_id FROM task_lanes p JOIN tasks t ON t.id=p.task_id "
                                     "WHERE t.state='ready' AND t.id IS NOT ?", (exclude,))}


def move(db, task_id, lane, index=None, pools=None):
    """Pin a queued task to `lane` at `index` (0 = starts first on that lane) among the tasks queued there, or unpin it
    when lane is empty. Persists in task_lanes; pick() and assign_lane() honor it. A running task keeps its lane."""
    row = db.execute('SELECT * FROM tasks WHERE id=?', (task_id,)).fetchone()
    if row is None:
        return {'error': 'no such task'}
    if row['state'] not in ('ready', 'waiting', 'needs-human'):
        return {'error': f"a {row['state']} task cannot move lanes"}
    if not lane:
        db.execute('DELETE FROM task_lanes WHERE task_id=?', (task_id,))
        return {'ok': True, 'ref': row['ref'], 'lane': None}
    if not lane_allowed(row, lane, pools):
        return {'error': f"{row['ref']} cannot run on {lane}: it takes only {', '.join(allowed_lanes(row, pools))}"}
    queued = [r[0] for r in db.execute(
        "SELECT p.task_id FROM task_lanes p JOIN tasks t ON t.id=p.task_id WHERE p.lane_id=? AND p.task_id!=? AND "
        "t.state IN ('ready','waiting','needs-human') ORDER BY p.rank, p.task_id", (lane, task_id))]
    index = len(queued) if index is None else max(0, min(int(index), len(queued)))
    queued.insert(index, task_id)
    now = time.time()
    db.execute('BEGIN IMMEDIATE')
    try:
        db.execute('DELETE FROM task_lanes WHERE task_id=?', (task_id,))
        for rank, tid in enumerate(queued, 1):
            db.execute('INSERT INTO task_lanes(task_id, lane_id, rank, at) VALUES(?,?,?,?) ON CONFLICT(task_id) DO '
                       'UPDATE SET lane_id=excluded.lane_id, rank=excluded.rank', (tid, lane, rank, now))
        db.commit()
    except BaseException:
        db.rollback()
        raise
    return {'ok': True, 'ref': row['ref'], 'lane': lane, 'position': index + 1}


def assign_lane(db, row, pools=None):
    """The task's pinned lane when free; else the first free lane ID of this row's class (seat() order) that no Ready
    pinned task is waiting for; else any free lane of its class; else any free lane ID; else ''. Free = held by no
    unended attempt."""
    watchdog_refresh(db)
    taken = taken_lanes(db)
    ids = lane_ids(pools)
    if row:
        pin = db.execute('SELECT lane_id FROM task_lanes WHERE task_id=?', (row['id'],)).fetchone()
        if pin and pin[0] not in taken and lane_allowed(row, pin[0], pools):
            return pin[0]
    mine = [lane for pool in (POOLS_FOR[lane_class(row)] if row else ()) for lane in ids.get(pool, ())]
    wanted = pinned_ready_lanes(db, row['id'] if row else None)
    for lane in [x for x in mine if x not in wanted] + mine:
        if lane not in taken:
            return lane
    return next((lane for pool in ids for lane in ids[pool] if lane not in taken), '')


def seat(pools, used, row):
    """The pool this row takes, or None."""
    for p in POOLS_FOR[lane_class(row)]:
        if used.get(p, 0) < pools.get(p, 0):
            return p
    return None


def occupancy(rows, pools):
    """{pool: lanes used} by running rows, most-restricted class seated first. A row that fits nowhere holds nothing."""
    used = {}
    rank = list(POOLS_FOR)
    for r in sorted(rows, key=lambda r: rank.index(lane_class(r))):
        p = seat(pools, used, r)
        if p:
            used[p] = used.get(p, 0) + 1
    return used


def _who(task):
    """The stored contract capability, '' when the task predates capability storage."""
    try:
        return (task['who'] or '').strip().lower()
    except (KeyError, IndexError, TypeError):
        return ''


def _requeue_host_check(db, task_id, note=''):
    """Re-enqueue the trusted-host check for a person-requeued task. Returns a short
    description of the check, or None when no runnable check can be recovered. Uses the
    task's last check row; falls back to matching its note."""
    from . import trusted_host
    trusted_host.ensure(db)
    row = db.execute('SELECT tag, arg, gui FROM trusted_host_checks WHERE task_id=? ORDER BY id DESC LIMIT 1',
                     (task_id,)).fetchone()
    found = (row[0], row[1], bool(row[2])) if row else trusted_host.match(note)
    if not found:
        return None
    trusted_host.enqueue(db, task_id, found, trusted_host.not_before(note))
    return f"{found[0]} {found[1]}".strip()


def refuse_non_lane(db, task):
    """True when this Ready task must never reach a lane: its contract Who can do it is
    not lane-runnable, whatever its state history. Ladder steps 7 and 5 run
    first: an unknown Who is mapped to the closest real capability (a
    'modelmind' / course-name / 'lane.' Who becomes a lane task and runs),
    and a trusted-host task gets its check re-enqueued and returns to
    waiting. A remaining non-lane capability goes through the gate: 'paid'
    spends money (emergency, Aria), 'human' goes to Aria unless the task
    names Tim/Jihyun/Caleb as the resolver (step 12); anything else waits
    instead of parking to a person."""
    from . import escalate, intake, store, trusted_host
    trusted_host.ensure(db)
    who = _who(task)
    if not who:
        if not db.execute('SELECT 1 FROM trusted_host_checks WHERE task_id=?', (task['id'],)).fetchone():
            return False
        who = 'trusted-host'
    mapped = escalate.map_who(who)
    if mapped and mapped != who:
        db.execute('UPDATE tasks SET who=? WHERE id=?', (mapped, task['id']))
        escalate.record_step(db, task['ref'], 7, 'done', f"mapped Who {who!r} to {mapped}")
        who = mapped
    if who in intake.RUNS_IN_LANE:
        return False
    if who == 'trusted-host':
        note = store.task(db, task['id'])['note']
        desc = _requeue_host_check(db, task['id'], note)
        if desc:
            store.set_state(db, task['id'], 'waiting',
                            f'trusted-host check re-enqueued after person requeue: {desc}')
            return True
        # No closed check: the lane runs it. Lanes are unconfined gui/501 children since Seatbelt was deleted
        # (nexus-office 704ddca, Aria 2026-12-09), so they hold the same host access a trusted-host check would.
        return False
    row = store.task(db, task['id'])
    decision = escalate.decide(db, row, f'Who can do it: {who}; a person does this, never a lane',
                               context={'budget_spent': True, 'who_raw': who, 'who_mapped': who,
                                        'explicit_person': who in ('human', 'paid')})
    _apply_gate(db, row, decision, f'Who can do it: {who}; a person does this, never a lane')
    return True


def _apply_gate(db, task, decision, fallback_note):
    """Apply a ladder decision to a task row: 'aria'/'others' park to
    needs-human with the named owner; anything else waits (or stays Ready
    on 'ready'/'route'/'retry') with the reason recorded."""
    from . import store
    if decision['action'] == 'aria':
        store.set_state(db, task['id'], store.NEEDS_PERSON,
                        f'{fallback_note} [ladder step 11: emergency: {decision["emergency"]}]')
        db.execute('UPDATE tasks SET owner=? WHERE id=?', ('user', task['id']))
    elif decision['action'] == 'others':
        store.set_state(db, task['id'], store.NEEDS_PERSON,
                        f'{fallback_note} [ladder step 12: {decision["reason"]}]')
        db.execute('UPDATE tasks SET owner=? WHERE id=?', (decision['person'], task['id']))
    elif decision['action'] in ('ready', 'route', 'retry'):
        store.set_state(db, task['id'], 'ready', decision['reason'])
    else:
        store.set_state(db, task['id'], 'waiting', f'{fallback_note} [ladder: {decision["reason"]}]')


def pick(db, free, caps=None, freed=(), skip=(), reserve=0, pools=None):
    """Ready tasks to start, in order(). caps = {lane group: max agents} (runner/workspace.py lanes()); a group
    with backlog may borrow up to BORROW more only when a lane would otherwise sit idle. One lane per lesson key.
    MAX_PER_REPO caps lanes per repo at 4, hard: no borrowing past it, and the starved pick respects it too.
    freed = running task ids to treat as stopped. skip = ready task ids this tick already tried to start.
    reserve = worker slots held for TBS: while fewer than `reserve` TBS lanes run, non-TBS work leaves that many of
    the free slots empty, so a TBS task arriving next tick starts at once instead of waiting for a lane to end.
    pools = allocation(cfg): when set, each pick takes a seat in its class's pools instead of group caps, borrow and
    reserve; the hotfix seat holds only a hotfix, and a hotfix passes the per-repo cap."""
    if free <= 0:
        return []
    from . import dependencies, trusted_host, workspace
    trusted_host.ensure(db)
    ineligible = dependencies.refresh(db)
    watchdog_refresh(db)
    escalate_missing_deadline(db)
    from . import escalate, fallback, store
    for r in db.execute("SELECT id,ref,attempts,who FROM tasks WHERE state='ready'").fetchall():
        if refuse_non_lane(db, r):
            continue
        if store.budget_spent(db, r['ref']) and not store.budget_released(db, r):
            # Ladder step 8: a stopped task is re-triable when its blocker is
            # fixed. Probe first (a source edit alone never releases it);
            # only if the probe finds nothing does the gate decide.
            task = store.task(db, r['id'])
            if escalate.probe_fix(db, task):
                store.set_state(db, r['id'], 'ready', 'blocker fixed; failure budget released, retrying')
                continue
            # A spent budget falls back to an option this task has not tried today (Aria, Dec 10 2026); the
            # ladder below decides only once every option is spent.
            if fallback.try_fallback(db, task, f"failure budget spent: {(task.get('note') or '')[:160]}"):
                continue
            decision = escalate.decide(db, task, 'failure budget spent',
                                       context={'budget_spent': True,
                                                'who_raw': task.get('who', ''),
                                                'who_mapped': escalate.map_who(task.get('who', '')) or '',
                                                'dep_refs': [d for (d,) in db.execute(
                                                    'SELECT dependency_ref FROM task_dependencies WHERE ref=?',
                                                    (r['ref'].lower(),))]})
            _apply_gate(db, task, decision, 'failure budget spent')
    caps = caps or {}
    now = time.time()
    running = [r for r in db.execute("SELECT * FROM tasks WHERE state='running'").fetchall() if r['id'] not in freed]
    # Only Ready work, never a task the trusted-host queue owns.
    rows = sorted(db.execute("SELECT * FROM tasks WHERE state='ready' AND NOT EXISTS "
                            "(SELECT 1 FROM trusted_host_checks c WHERE c.task_id=tasks.id AND c.state='pending')").fetchall(),
                  key=order)
    rows = [r for r in rows if r['repo'].lower() not in ASK_ONLY_REPOS]
    rows = [r for r in rows if r['ref'].lower() not in ineligible and not r['split_parent'] and r['id'] not in skip]
    grp = lambda r: workspace.group(r['repo'])
    repo = lambda r: r['repo'].lower()
    used = {}
    repo_used = {}
    for r in running:
        used[grp(r)] = used.get(grp(r), 0) + 1
        repo_used[repo(r)] = repo_used.get(repo(r), 0) + 1
    held = {lesson_key(r) for r in running} - {None}
    if pools is not None:
        return _pick_pools(rows, running, free, pools, repo_used, held, pins(db), taken_lanes(db))
    tbs_running = sum(1 for r in running if is_tbs(r))
    out = []

    def room(r):  # non-TBS work never takes a slot still reserved for TBS
        if is_tbs(r):
            return True
        unfilled = max(0, reserve - tbs_running - sum(1 for o in out if is_tbs(o)))
        return len(out) < free - unfilled
    out = [r for r in starved(db, rows, ineligible, now, repo_used)
           if (lesson_key(r) is None or lesson_key(r) not in held) and room(r)]
    for r in out:
        used[grp(r)] = used.get(grp(r), 0) + 1
        repo_used[repo(r)] = repo_used.get(repo(r), 0) + 1
        held.add(lesson_key(r))
    # Tier-major: tier 1 gets its borrow pass before tier 2 gets any slot, so a lane-group cap never lets
    # lower-tier work take a slot a tier-1 task could have borrowed.
    for t, borrow in ((t, b) for t in (1, 2, 3) for b in (0, BORROW)):
        for r in (r for r in rows if tier(r) == t):
            if len(out) >= free:
                return out
            if any(o['id'] == r['id'] for o in out):
                continue
            key, g = lesson_key(r), grp(r)
            if key and key in held:  # one lane per lesson: two lanes on one lesson undo each other's releases
                continue
            if g in caps and used.get(g, 0) >= caps[g] + borrow:
                continue
            if repo_used.get(repo(r), 0) >= MAX_PER_REPO:
                continue  # hard cap: one repo never gets more than MAX_PER_REPO lanes, borrowed or not
            if not room(r):
                continue
            out.append(r)
            used[g] = used.get(g, 0) + 1
            repo_used[repo(r)] = repo_used.get(repo(r), 0) + 1
            held.add(key)
    return out


def _pick_pools(rows, running, free, pools, repo_used, held, pinned=None, taken=()):
    """Fixed allocation: order() decides who goes first (hotfix, tier 1, tier 2, deadline), seat() whether a lane of
    the task's class is free. A hotfix never queues behind other work: only a hotfix ever fills the hotfix seat.
    A pinned task (task_lanes) starts only on its own lane, only when it is first by rank among the Ready tasks pinned
    there, and an unpinned task never takes a lane a Ready pinned task is waiting for."""
    used = occupancy(running, pools)
    pinned = {t: v for t, v in (pinned or {}).items()}
    pinned = {r['id']: pinned[r['id']] for r in rows if r['id'] in pinned and lane_allowed(r, pinned[r['id']][0], pools)}
    head = {}
    for tid, (lane, rank) in sorted(pinned.items(), key=lambda kv: (kv[1][1], kv[0])):
        head.setdefault(lane, tid)
    claimed = set(taken)
    wanted = set(head)
    ids = lane_ids(pools)
    out = []
    for r in rows:
        if len(out) >= free:
            break
        key = lesson_key(r)
        if key and key in held:  # one lane per lesson
            continue
        if not is_hotfix(r) and repo_used.get(r['repo'].lower(), 0) >= MAX_PER_REPO:
            continue
        if r['id'] in pinned:
            lane = pinned[r['id']][0]
            if head[lane] != r['id'] or lane in claimed:
                continue
            p = lane_pool(lane, pools)
            if used.get(p, 0) >= pools.get(p, 0):
                continue
        else:
            p = seat(pools, used, r)
            if p is None:
                continue
            lane = next((x for q in POOLS_FOR[lane_class(r)] for x in ids.get(q, ())
                         if x not in claimed and x not in wanted), None)
            if lane is None:
                continue
            if lane_pool(lane, pools) != p:
                p = lane_pool(lane, pools)
                if used.get(p, 0) >= pools.get(p, 0):
                    continue
        claimed.add(lane)
        used[p] = used.get(p, 0) + 1
        repo_used[r['repo'].lower()] = repo_used.get(r['repo'].lower(), 0) + 1
        held.add(key)
        out.append(r)
    return out


def starved(db, rows, ineligible, now, repo_used=None):
    """free > 0 here, so a worker is idle. The earliest-deadline Ready task waiting past STARVE_S is alerted once and
    taken first, bypassing lane caps for this one slot; past ESCALATE_S it is escalated with the reason. The
    per-repo cap is NOT bypassed: a repo already at MAX_PER_REPO lanes waits, however starved its task is."""
    from .loop import alert
    queued = min(db.execute("SELECT * FROM tasks WHERE state='ready' AND deadline>0").fetchall(), key=order, default=None)
    if not queued or now - queued['updated'] < STARVE_S:
        return []
    repo_at_cap = bool(repo_used) and repo_used.get(queued['repo'].lower(), 0) >= MAX_PER_REPO
    age = round((now - queued['updated']) / 60)
    if now - queued['updated'] >= ESCALATE_S and STARVED.get(queued['id']) != 'escalated':
        why = ('DAG: a dependency is open' if queued['ref'].lower() in ineligible
               else 'split tracker: its children carry the work' if queued['split_parent']
               else 'per-repo cap: 4 lanes already on this repo' if repo_at_cap
               else 'lane caps, lesson lock or account capacity kept it out')
        STARVED[queued['id']] = 'escalated'
        alert('starvation_escalated', queued['ref'], f'Ready for {age} min with a worker idle; reason: {why}')
    elif queued['id'] not in STARVED:
        STARVED[queued['id']] = 'alerted'
        if repo_at_cap:
            alert('starvation', queued['ref'],
                  f'Ready for {age} min with a worker idle; per-repo cap of {MAX_PER_REPO} lanes on '
                  f'{queued["repo"]} keeps it out until a lane on that repo frees')
        else:
            alert('starvation', queued['ref'], f'Ready for {age} min with a worker idle; taking it next past lane caps')
    if repo_at_cap:
        return []  # hard cap: never a 5th lane on one repo, even for a starved task
    return [r for r in rows if r['id'] == queued['id']]  # eligible rows only: never past a DAG or split


def lesson_key(row):
    """A workspace's key for the one thing a task changes (a lesson, a page), else None."""
    from . import workspace
    title = row['title'] if 'title' in row.keys() else ''
    return workspace.call(row['repo'] if 'repo' in row.keys() else '', 'lesson_key', title)
