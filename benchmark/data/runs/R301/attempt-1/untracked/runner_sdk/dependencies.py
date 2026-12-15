"""Declared task DAG. Only runner state done satisfies an edge; source closure does not."""
import re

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
    db.execute("UPDATE tasks SET state='queued', split_parent=1, note='split: waiting for children' WHERE lower(ref)=?", (ref.lower(),))


def refresh(db):
    """Return ineligible refs; persist actionable flags without changing task state."""
    rows = {r['ref'].lower(): r for r in db.execute('SELECT * FROM tasks')}
    edges = {}
    for ref, dependency in db.execute('SELECT ref,dependency_ref FROM task_dependencies UNION SELECT ref,dependency_ref FROM split_dependencies'):
        edges.setdefault(ref, []).append(dependency)
    # Iterative SCC traversal avoids Python's recursion limit for large split DAGs.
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
    blocked = set()
    # Fixed point handles parents of parents completed in the same refresh.
    changed = True
    while changed:
        changed = False
        for ref, row in rows.items():
            deps = edges.get(ref, ())
            if row['split_parent'] and row['state'] == 'queued' and deps and ref not in cycles and all(dep in rows and rows[dep]['state'] == 'done' for dep in deps):
                db.execute("UPDATE tasks SET state='done', note='split: all children done', updated=strftime('%s','now') WHERE id=?", (row['id'],))
                rows[ref] = dict(row, state='done')
                changed = True
    for ref, row in rows.items():
        reasons = []
        if ref in cycles:
            reasons.append('dependency cycle: break the Depends on cycle')
        for dep in edges.get(ref, ()):
            state = rows[dep]['state'] if dep in rows else 'missing'
            if state != 'done':
                reasons.append(f'{dep}: {state}' + ('; retry dependency or rework Depends on' if state in ('blocked', 'retired', 'failed') else ''))
        note = '; '.join(reasons)
        if note:
            blocked.add(ref)
        if note != row['dependency_note']:
            db.execute('UPDATE tasks SET dependency_note=? WHERE id=?', (note, row['id']))
    return blocked


def ready(db, ref):
    blocked = refresh(db)
    return bool(db.execute('SELECT 1 FROM tasks WHERE lower(ref)=?', (ref.lower(),)).fetchone()) and ref.lower() not in blocked
