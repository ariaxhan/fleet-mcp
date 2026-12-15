"""python3.12 -m runner.report [days]: how the runner is doing, from data it already records. Read-only.

Success and attempts (runner.sqlite), and per workspace (runner/workspace.py): step timings (its TIMINGS
jsonl) and which commands agents ran, its supported CLI (USED) vs what goes around it (BYPASS).
"""
import collections, json, os, re, sqlite3, statistics, sys, time
from pathlib import Path

DB = Path.home() / 'Library/Application Support/runner/runner.sqlite'
from . import workspace


def commands(path):
    for line in open(path, errors='ignore'):
        try:
            e = json.loads(line)
        except ValueError:
            continue
        it = e.get('item') or {}
        if e.get('type') == 'item.started' and it.get('type') == 'command_execution':
            yield it.get('command', '')
        m = e.get('message') if isinstance(e.get('message'), dict) else {}
        for b in m.get('content') if isinstance(m.get('content'), list) else []:
            if isinstance(b, dict) and b.get('type') == 'tool_use' and b.get('name') == 'Bash':
                yield b['input'].get('command', '')


def main(days=2.0):
    since = time.time() - days * 86400
    db = sqlite3.connect(DB); db.row_factory = sqlite3.Row
    rows = db.execute('SELECT * FROM attempts WHERE started>? AND ended IS NOT NULL', (since,)).fetchall()
    print(f'# runner, last {days:g} days: {len(rows)} finished attempts')
    by = collections.defaultdict(list)
    for r in rows:
        by[(r['account'] or '-', r['outcome'])].append((r['ended'] - r['started']) / 60)
    for (a, o), v in sorted(by.items()):
        print(f'  {a:16} {o:9} n={len(v):4} median={statistics.median(v):5.1f}m')
    done = sum(r['outcome'] == 'done' for r in rows)
    print(f'  done rate {100 * done / max(len(rows), 1):.0f}%')
    print('  top failure reasons:')
    for s, n in collections.Counter(r['summary'][:70] for r in rows if r['outcome'] != 'done').most_common(6):
        print(f'    {n:3} {s}')
    for w in workspace.load():
        report_workspace(w, rows, since)


def report_workspace(w, rows, since):
    TIMINGS = getattr(w, 'TIMINGS', None)
    if TIMINGS and TIMINGS.exists():
        steps = collections.defaultdict(list); fails = collections.Counter()
        for line in open(TIMINGS):
            try:
                e = json.loads(line)
            except ValueError:
                continue
            if e.get('start', '') < time.strftime('%Y-%m-%d', time.gmtime(since)):
                continue
            steps[(e['path'], e['step'])].append(e.get('s') or 0)
            fails[(e['path'], e['step'])] += e.get('outcome') not in ('ok', 'reused')
        print(f'# {w.NAME} step timings')
        for k, v in sorted(steps.items(), key=lambda x: -sum(x[1]))[:8]:
            print(f'  {k[0]:12} {k[1]:16} n={len(v):4} median={statistics.median(v):5.0f}s fail={fails[k]}')
    used, bypass = collections.Counter(), collections.Counter()
    USED, BYPASS = getattr(w, 'USED', {}), getattr(w, 'BYPASS', {})
    for r in rows:
        if r['account'] not in getattr(w, 'ACCOUNTS', {}) or not os.path.exists(r['log_path']):
            continue
        cmds = list(commands(r['log_path']))
        for name, pats, c in (('u', USED, used), ('b', BYPASS, bypass)):
            c.update({k for k, p in pats.items() if any(re.search(p, x, re.S) for x in cmds)})
    print(f'# {w.NAME} attempts using its CLI:', dict(used))
    print(f'# {w.NAME} attempts bypassing it:', dict(bypass))


if __name__ == '__main__':
    main(float(sys.argv[1]) if len(sys.argv) > 1 else 2.0)
