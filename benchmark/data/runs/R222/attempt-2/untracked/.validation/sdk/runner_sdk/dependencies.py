"""Declared task DAG. Only runner state done satisfies an edge; source closure does not.

Liveness: every wait points at a live task. The runner resolves a dead wait itself instead of parking the task
(Aria, Dec 8 2026: the runner cannot decide was the complaint, and she is right that it should):

- Rule 1 (missing dependency): a wait on a dependency with no task row -- the issue is missing, retired, or
  deleted -- can never clear, so the edge is dropped and the task proceeds. Orphaned edge rows for tasks that
  no longer exist are dropped with it (they can fake a cycle).
- Rule 2 (true cycle): a surviving cycle is broken deterministically by earliest deadline. Within a cycle the
  member due first drops its waits on other cycle members and runs first; the rest then wait on it normally.
  A missing deadline sorts last; ties break by creation time, then task id. No guessing about the work itself,
  just a fixed rule. Declared Depends-on edges are dropped before split edges, so a split parent keeps waiting
  for its children when it can.

A task parked as needs-human for exactly this dead wait is released once no dead wait remains, in the same refresh
or a later one: to waiting on its live dependencies, or to ready when none is left (its
note starts with 'waits on a dead dependency' and carries no ladder step 11/12 marker, so it was never an
emergency or other-resolver park). The pick-time failure-budget gate still applies, so a spent budget is not
bypassed. A wait on a task left with a person past its deadline is not a dead wait in this sense: it still goes
through the ladder gate (step 8), which waits unless it is an emergency or Aria cannot handle it."""
import re, time

_HEADER = re.compile(r'^\s*(?:#{1,6}\s*)?(?:\*\*)?Depends on(?:\*\*)?\s*:?[ \t]*(.*)$', re.I)
_REF = re.compile(r'(?:(?P<repo>[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+))?#(?P<number>\d+)')


def parse(body, repo):
    refs, active, fenced = [], False, False
    for line in (body or '').splitlines():
        if line.strip().startswith('```'):
            fenced = not fenced
            continue
        if fenced:
            continue
        match = _HEADER.match(line)
        if match:
            active, text = True, match.group(1)
        elif re.match(r'^\s*#{1,6}\s+Dependencies\s*$', line, re.I):
            active, text = True, ''
        elif re.match(r'^\s*#{1,6}\s+', line):
            active = False
            continue
        elif active:
            text = line
        else:
            continue
        for match in _REF.finditer(text):
            ref = f"{match.group('repo') or repo}#{int(match.group('number'))}".lower()
            if ref not in refs:
                refs.append(ref)
    return refs


def replace(db, ref, refs):
    ref = ref.lower()
    db.execute('DELETE FROM task_dependencies WHERE ref=?', (ref,))
    db.executemany('INSERT OR IGNORE INTO task_dependencies(ref,dependency_ref) VALUES(?,?)',
                   ((ref, dependency.lower()) for dependency in refs))


def split(db, ref, children):
    """A split ends planning, not delivery. Keep parent waiting on all children."""
    db.execute('DELETE FROM split_dependencies WHERE ref=?', (ref.lower(),))
    db.executemany('INSERT OR IGNORE INTO split_dependencies(ref,dependency_ref) VALUES(?,?)',
                   ((ref.lower(), child.lower()) for child in children))
    db.execute("UPDATE tasks SET state='ready', split_parent=1, note='split: waiting for children' WHERE lower(ref)=?", (ref.lower(),))


def escalate(db, row, note):
    """A wait that cannot clear by itself never sits as Waiting or Ready --
    and never parks to a person by itself either. The ladder gate decides:
    an emergency parks to Aria (step 11), a wait only Tim/Jihyun/Caleb can
    clear parks to them (step 12, only if Aria cannot handle it), and
    everything else waits, re-triable when the dependency clears."""
    from . import escalate as ladder
    from . import store
    if row['state'] not in ('ready', 'waiting'):
        return
    task = store.task(db, row['id']) or dict(row)
    dep_refs = [d for (d,) in db.execute(
        'SELECT dependency_ref FROM task_dependencies WHERE ref=? '
        'UNION SELECT dependency_ref FROM split_dependencies WHERE ref=?',
        (row['ref'].lower(), row['ref'].lower()))]
    decision = ladder.decide(db, task, note, context={
        'budget_spent': True, 'who_raw': task.get('who', ''),
        'who_mapped': ladder.map_who(task.get('who', '')) or '',
        'dep_refs': dep_refs})
    if decision['action'] == 'aria':
        db.execute("UPDATE tasks SET state='needs-human', note=?, updated=? WHERE id=?",
                   (note + f" [ladder step 11: emergency: {decision['emergency']}]", time.time(), row['id']))
        db.execute('UPDATE tasks SET owner=? WHERE id=?', ('user', row['id']))
    elif decision['action'] == 'others':
        db.execute("UPDATE tasks SET state='needs-human', note=?, updated=? WHERE id=?",
                   (note + f" [ladder step 12: {decision['reason']}]", time.time(), row['id']))
        db.execute('UPDATE tasks SET owner=? WHERE id=?', (decision['person'], row['id']))
    elif decision['action'] in ('ready', 'route', 'retry'):
        db.execute("UPDATE tasks SET state='ready', note=?, updated=? WHERE id=?",
                   (decision['reason'], time.time(), row['id']))
    else:
        store.set_state(db, row['id'], 'waiting', note + f" [ladder: {decision['reason']}]")


def _cycles(rows, edges):
    """The set of refs in a dependency cycle (iterative SCC traversal)."""
    nodes = set(rows) | set(edges)
    reverse = {}
    for ref, deps in edges.items():
        for dep in deps:
            nodes.add(dep)
            reverse.setdefault(dep, []).append(ref)
    visited, ordered = set(), []
    for root in sorted(nodes):
        if root in visited:
            continue
        visited.add(root)
        stack = [(root, iter(edges.get(root, ())))]
        while stack:
            ref, children = stack[-1]
            dep = next(children, None)
            if dep is None:
                ordered.append(ref)
                stack.pop()
            elif dep not in visited:
                visited.add(dep)
                stack.append((dep, iter(edges.get(dep, ()))))
    visited, cycles = set(), set()
    for root in reversed(ordered):
        if root in visited:
            continue
        component, stack = [], [root]
        visited.add(root)
        while stack:
            ref = stack.pop()
            component.append(ref)
            for dep in reverse.get(ref, ()):
                if dep not in visited:
                    visited.add(dep)
                    stack.append(dep)
        if len(component) > 1 or root in edges.get(root, ()):
            cycles.update(component)
    return cycles


def _deadline_key(row, ref):
    """Sort key for the cycle tiebreak: earliest deadline first; a missing
    deadline sorts last; ties break by creation time, then task id, then
    ref. A missing row (orphaned edge) sorts last -- it can never run."""
    if row is None:
        return (True, 0, 0, 0, ref)
    deadline = row['deadline']
    return (deadline is None, deadline if deadline is not None else 0,
            row['created'] or 0, row['id'], ref)


def _delete_edge(db, edges, ref, dep):
    """Delete one dependency edge from both tables and the in-memory graph."""
    db.execute('DELETE FROM task_dependencies WHERE ref=? AND dependency_ref=?', (ref, dep))
    db.execute('DELETE FROM split_dependencies WHERE ref=? AND dependency_ref=?', (ref, dep))
    if dep in edges.get(ref, ()):
        edges[ref].remove(dep)


def _drop_missing_edges(db, rows, edges):
    """Rule 1: drop waits on dependencies with no task row.

    A wait on a missing, retired, or deleted dependency can never clear, so
    the edge is dropped and the task proceeds instead of parking. Orphaned
    edge rows for tasks that no longer exist are dropped too -- they mean
    nothing and can fake a cycle. Only tasks that can still run (ready /
    waiting / needs-human) are touched; done and running tasks keep their
    history. Returns the dropped (ref, dep) pairs."""
    dropped = []
    live = ('ready', 'waiting', 'needs-human')
    for ref, dep in list(db.execute(
            'SELECT ref,dependency_ref FROM task_dependencies '
            'UNION SELECT ref,dependency_ref FROM split_dependencies')):
        owner = rows.get(ref)
        if owner is None:
            _delete_edge(db, edges, ref, dep)
            dropped.append((ref, dep))
        elif owner['state'] in live and dep not in rows:
            _delete_edge(db, edges, ref, dep)
            dropped.append((ref, dep))
    return dropped


def _hold_edges(rows):
    """A waiting task's lane-reported hold on another live task's issue (hold_dependencies, not yet CLOSED) is a
    wait edge too. It is not a declared row, so it can join a cycle the DAG alone cannot see: nexus-office#1527
    held on its child #1671 while #1671/#1672 declared Depends on #1527, and all three waited forever (Dec 10)."""
    import json
    held = {}
    for ref, row in rows.items():
        if row['state'] != 'waiting' or not row['hold_dependencies']:
            continue
        try:
            refs = json.loads(row['hold_dependencies'])
        except ValueError:
            continue
        if isinstance(refs, dict):
            held[ref] = [dep.lower() for dep, state in refs.items() if state != 'CLOSED' and dep.lower() in rows]
    return {ref: deps for ref, deps in held.items() if deps}


def _break_cycles(db, rows, edges, held=None):
    """Rule 2: break surviving dependency cycles by earliest deadline.

    Within a cycle the member due first drops its waits on other cycle
    members and runs first; the rest then wait on it normally. Declared
    Depends-on edges are dropped before split edges, so a split parent
    keeps waiting for its children when it can. Loops until no cycle
    survives: dropping one member's edges can leave a smaller cycle
    behind (a fully-connected trio still cycles after the first member's
    edges go). Returns the dropped (ref, dep) pairs."""
    dropped, held = [], held or {}
    while True:
        graph = {ref: list(edges.get(ref, ())) + list(held.get(ref, ())) for ref in set(edges) | set(held)}
        cycles = _cycles(rows, graph)
        if not cycles:
            return dropped
        # A hold edge is the lane's observation, not a row to delete: break at a member with a declared edge.
        breakable = [ref for ref in cycles if any(dep in cycles for dep in edges.get(ref, ()))]
        if not breakable:
            return dropped
        member = min(breakable, key=lambda ref: _deadline_key(rows.get(ref), ref))
        internal = [dep for dep in edges.get(member, ()) if dep in cycles]
        declared = [dep for dep in internal if db.execute(
            'SELECT 1 FROM task_dependencies WHERE ref=? AND dependency_ref=?',
            (member, dep)).fetchone()]
        for dep in declared or internal:
            _delete_edge(db, edges, member, dep)
            dropped.append((member, dep))


def refresh(db, now=None):
    """Return ineligible refs; persist dependency notes; resolve dead waits; release a dependency wait once every
    dependency is done."""
    now = time.time() if now is None else now
    rows = {r['ref'].lower(): r for r in db.execute('SELECT * FROM tasks')}
    edges = {}
    for ref, dependency in db.execute('SELECT ref,dependency_ref FROM task_dependencies UNION SELECT ref,dependency_ref FROM split_dependencies'):
        edges.setdefault(ref, []).append(dependency)
    # Rule 1: a wait on a missing dependency can never clear. Drop the edge
    # (and orphaned rows) instead of parking the task.
    dropped_missing = _drop_missing_edges(db, rows, edges)
    # Iterative SCC traversal avoids Python's recursion limit for large split DAGs.
    cycles = _cycles(rows, edges)
    if cycles:
        # Ladder step 8: a cycle may have a stale link to break. Drop cycle
        # edges to an already-done task, then recompute: a cycle that only
        # existed through a stale link is gone, and its members run. (Missing
        # targets are already gone via rule 1.)
        dropped = [(ref, dep) for ref in cycles for dep in list(edges.get(ref, ()))
                   if dep in cycles and dep in rows and rows[dep]['state'] == 'done']
        for ref, dep in dropped:
            _delete_edge(db, edges, ref, dep)
        if dropped:
            cycles = _cycles(rows, edges)
    # Rule 2: break a surviving cycle by earliest deadline.
    dropped_cycle = _break_cycles(db, rows, edges, _hold_edges(rows))
    if dropped_cycle:
        cycles = _cycles(rows, edges)
    resolved = {ref for ref, _dep in dropped_missing + dropped_cycle}
    blocked = set()
    # Fixed point handles parents of parents completed in the same refresh.
    changed = True
    while changed:
        changed = False
        for ref, row in rows.items():
            deps = edges.get(ref, ())
            if row['split_parent'] and row['state'] == 'ready' and deps and ref not in cycles and all(dep in rows and rows[dep]['state'] == 'done' for dep in deps):
                db.execute("UPDATE tasks SET state='done', note='split: all children done', updated=strftime('%s','now') WHERE id=?", (row['id'],))
                rows[ref] = dict(row, state='done')
                changed = True
    for ref, row in rows.items():
        reasons, dead = [], []
        if ref in cycles:
            reasons.append('dependency cycle: break the Depends on cycle')
            dead.append('dependency cycle')
        for dep in edges.get(ref, ()):
            target = rows.get(dep)
            state = target['state'] if target is not None else 'missing'
            if state == 'done':
                continue
            reasons.append(f'{dep}: {state}')
            if target is None:
                dead.append(f'{dep} is missing or deleted')
            elif state == 'needs-human' and target['deadline'] and target['deadline'] < now:
                dead.append(f'{dep} is with a person past its deadline')
        note = '; '.join(reasons)
        if note:
            blocked.add(ref)
        if note != row['dependency_note']:
            db.execute('UPDATE tasks SET dependency_note=? WHERE id=?', (note, row['id']))
        if dead:
            escalate(db, row, 'waits on a dead dependency: ' + '; '.join(dead) + '. Rework the wait or close it.')
        elif not reasons and row['state'] == 'waiting' and (edges.get(ref) or ref in resolved) and 'runner:off' not in row['note']:
            # Aria, Dec 10 2026: a blocked task unblocks when its blocker is done, whatever its note says (a
            # ladder or budget stop rewrites the note, which used to strand it). A spent failure budget is
            # released once per completed dependency set (escalate.probe_fix records it), so this never spins.
            _release_done(db, row, sorted(edges.get(ref, ())), now)
        elif row['state'] == 'needs-human' and row['note'].startswith('waits on a dead dependency') and 'ladder step 11' not in row['note'] and 'ladder step 12' not in row['note']:
            # The dead wait that parked this task is gone: resolved by the rules
            # above in this pass, or in an earlier one (a park whose edge was
            # dropped before this refresh would otherwise stay parked forever).
            # Live waits left: it waits on them in the queue. None: it runs; the
            # pick-time failure-budget gate still applies.
            pending = [dep for dep in edges.get(ref, ()) if rows.get(dep) is not None and rows[dep]['state'] != 'done']
            if pending:
                from . import store
                store.set_state(db, row['id'], 'waiting', 'waits on ' + ', '.join(pending))
            else:
                db.execute("UPDATE tasks SET state='ready', note='dead dependency resolved; dependencies done', updated=? WHERE id=?", (now, row['id']))
    return blocked


def _release_done(db, row, deps, now):
    from . import escalate, store
    if store.budget_spent(db, row['ref']):
        task = store.task(db, row['id'])
        probe = 'dependencies done: ' + (', '.join(deps) or 'dead wait resolved')
        if not escalate.probe_fix(db, task, extra_probes=[probe]):
            return  # this completion already released the budget once; the note keeps naming the real stop
        if store.task(db, row['id'])['state'] == 'ready':
            return
    db.execute("UPDATE tasks SET state='ready', note=?, updated=? WHERE id=?",
               ('dependencies done' + (f" ({', '.join(deps)})" if deps else '') + f"; was: {row['note'][:300]}",
                now, row['id']))


def ready(db, ref):
    blocked = refresh(db)
    return bool(db.execute('SELECT 1 FROM tasks WHERE lower(ref)=?', (ref.lower(),)).fetchone()) and ref.lower() not in blocked
