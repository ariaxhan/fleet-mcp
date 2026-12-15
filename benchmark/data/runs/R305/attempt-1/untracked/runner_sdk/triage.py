"""Urgency classes and lane allocation (Aria 2026-11-17).

P0 live broken: users affected now (outage, leak, sign-in/payment failure, a human calls it broken).
P1 due: time-bound work (a workspace's deadlines, "this week", emergencies).
P2 client asks: requests from a workspace's client not tied to a deadline.
P3 quality: product work (default). Rises to P2 after AGE_S so nothing starves.
P4 internal: runner, tooling, cleanup.

A workspace's classify() decides first (runner/workspace.py); these generic rules are the fallback.
Every lane takes the most urgent work first; RESERVED lanes take only P0/P1, so urgent work always
has room. A queued P0 with every lane busy stops one running P4 agent (it requeues, attempt not counted).
"""
import re, time

AGE_S = 3 * 86400
BORROW = 2  # extra lanes a group with backlog may take when they would otherwise idle
LABEL = re.compile(r'^p([0-4])$')
URGENT_LABELS = {'urgent', 'broken', 'emergency', 'p0-urgent'}
P0 = re.compile(r'broken|leak|can.?t (log|sign|open|pay)|sign-?in|log-?in fail|payment|entitlement|refund fail|'
                r'outage|\bdown\b|error on (the )?live|missing image|blank page', re.I)
P1 = re.compile(r'^live:|records disagree|emergency|this week|due (today|tomorrow)', re.I)
INTERNAL_REPOS = ()
# Ask-only repos: questions for Aria, never executable work. There is no
# checkout for a lane to work in; Aria answers in Office or on the issue.
# pick() never returns these, so an answered ask can never reach a lane.
ASK_ONLY_REPOS = ()


def classify(title, body='', labels=(), repo='', source='github'):
    """(priority, reason). Title decides P0/P1 so a passing mention in a body cannot jump the queue."""
    labels = {l.lower() for l in labels}
    # GitHub p0-p2 labels often carry a team's own meanings, so only
    # 'urgent' raises a task; a p3/p4 label may lower one.
    for l in labels:
        m = LABEL.match(l)
        if m and int(m.group(1)) >= 3:
            return int(m.group(1)), f'label {l}'
    if labels & URGENT_LABELS:
        return 0, 'urgent label'
    from . import workspace
    ws = workspace.call(repo, 'classify', title, body, labels, repo, source)
    if ws:
        return ws
    if P0.search(title):
        return 0, 'live broken: ' + P0.search(title).group(0)
    if P1.search(title):
        return 1, 'due: ' + P1.search(title).group(0)
    if repo.lower() in INTERNAL_REPOS or 'chore' in labels:
        return 4, 'internal'
    if source != 'github':
        return 2, 'client ask'
    return 3, 'quality'


def effective(row, now=None):
    p = row['priority']
    if p == 3 and (now or time.time()) - (row['created'] or row['updated']) > AGE_S:
        return 2
    return p


def pick(db, free, low_free, caps=None, freed=()):
    """Queued tasks to start: most urgent first, fresh before retries within a class, then oldest.
    low_free = lanes left for P2-P4 after the reserved urgent lanes. caps = {lane group: max agents}
    (runner/workspace.py lanes()); a group with backlog may borrow up to BORROW more only when a lane
    would otherwise sit idle. One lane per lesson key. freed = running task ids to treat as stopped."""
    if free <= 0:
        return []
    from . import dependencies, workspace
    ineligible = dependencies.refresh(db)
    caps = caps or {}
    now = time.time()
    running = [r for r in db.execute("SELECT * FROM tasks WHERE state='running'").fetchall() if r['id'] not in freed]
    rows = sorted(db.execute("SELECT * FROM tasks WHERE state='queued' AND NOT EXISTS "
                            "(SELECT 1 FROM dropped_refs WHERE dropped_refs.ref=tasks.ref)").fetchall(),
                  key=lambda r: (effective(r, now), r['attempts'], r['id']))
    # Ask-only repos are answered by Aria, never worked by lanes: an answered ask
    # requeues (office_summary.answer) but must never enter a lane queue.
    rows = [r for r in rows if (r['repo'] if 'repo' in r.keys() else '').lower() not in ASK_ONLY_REPOS]
    rows = [r for r in rows if r['ref'].lower() not in ineligible and not r['split_parent']]
    grp = lambda r: workspace.group(r['repo']) if 'repo' in r.keys() else 'personal'
    used = {}
    for r in running:
        used[grp(r)] = used.get(grp(r), 0) + 1
    held = {lesson_key(r) for r in running} - {None}
    out = []
    for borrow in (0, BORROW):
        for r in rows:
            if len(out) >= free:
                return out
            if r in out:
                continue
            key, g = lesson_key(r), grp(r)
            if key and key in held:  # one lane per lesson: two lanes on one lesson undo each other's releases
                continue
            if g in caps and used.get(g, 0) >= caps[g] + borrow:
                continue
            if effective(r, now) >= 2:
                if g in caps and caps[g] > 1 and used.get(g, 0) >= caps[g] - 1 + borrow:
                    continue  # each group keeps its last lane for P0/P1 (Aria 2026-11-18)
                if low_free <= 0:
                    continue
                low_free -= 1
            out.append(r)
            used[g] = used.get(g, 0) + 1
            held.add(key)
    return out


def lesson_key(row):
    """A workspace's key for the one thing a task changes (a lesson, a page), else None."""
    from . import workspace
    title = row['title'] if 'title' in row.keys() else ''
    return workspace.call(row['repo'] if 'repo' in row.keys() else '', 'lesson_key', title)
