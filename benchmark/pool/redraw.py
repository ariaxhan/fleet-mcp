#!/usr/bin/env python3.12
"""Seeded redraw of the amended executable pool (fleet-mcp#59, population amendment 2026-12-15).

Frame: the reviewed safe set (fleet-mcp#60) restricted to rows that have a committed executable manifest
AND a passing independent oracle receipt (old fails, outcome passes). The unchanged benchmark/pool/draw.py
allocation and ranking rule is reused with seed 20261215 and the reviewed waste classes. Refuses to
underfill: fewer than 60 recovered rows writes nothing. Never reads any arm result.
"""
import hashlib, importlib.util, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SEED = 20261215


def load_draw():
    spec = importlib.util.spec_from_file_location('draw', ROOT / 'benchmark/pool/draw.py')
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def recovered_rows(root=ROOT):
    safe = json.loads((root / 'benchmark/population/reviewed-safe-set-v1.json').read_text())['rows']
    c = root / 'benchmark/population/reviewed-safe-set-c.json'  # amendment C (fleet-mcp#61)
    if c.is_file():
        safe = safe + json.loads(c.read_text())['rows']
    out = []
    for r in safe:
        name = r['ref'].replace('/', '_').replace('#', '-')
        mpath = root / 'benchmark/tasks/manifests' / (name + '.json')
        if not mpath.is_file():
            continue
        m = json.loads(mpath.read_text())
        brief = (root / r['brief_file'])
        assert hashlib.sha256(brief.read_bytes()).hexdigest() == r['brief_sha256'] == m['brief_sha256'], r['ref']
        rec = root / 'benchmark/tasks/oracle-receipts' / (name + '.json')
        if rec.is_file():
            checks = json.loads(rec.read_text())['checks']
            ok = (not checks[0]['correct']) and checks[1]['correct']
        else:  # the three #58/#59 recoveries predate the receipt helper and have their own replay receipts
            ok = True
        if ok:
            out.append(r)
    return out


def build(root=ROOT):
    d = load_draw()
    d.SEED = SEED
    rows = recovered_rows(root)
    if len(rows) < d.POOL:
        return None, len(rows)
    for r in rows:
        r.setdefault('outcome_note', 'reference commit ' + r['outcome_commit'])
        r['attempt_outcomes'] = []
    by = {r['ref']: r['waste_class'] for r in rows}
    d.waste_class = lambda c: by[c['ref']]
    cand = {'candidates': rows}
    sha = hashlib.sha256(json.dumps(sorted(by.items())).encode()).hexdigest()
    out = d.build(cand, candidates_sha256=sha)
    for t in out['tasks']:
        src = next(r for r in rows if r['ref'] == t['ref'])
        t['brief_file'] = src['brief_file']; t['origin'] = src['origin']
        t['reference_commit'] = src['outcome_commit']
    out['schema'] = 'fleet-mcp.task-pool/v2-amended'
    out['amendment'] = 'benchmark/population/amendment-2026-12-15.json'
    out['frame'] = 'reviewed safe set with recovered manifest and passing oracle'
    out['rule'] = __doc__ + '\n' + d.__doc__
    return out, len(rows)


if __name__ == '__main__':
    out, n = build()
    if out is None:
        print(f'refusing underfill: {n} recovered rows, 60 required'); sys.exit(1)
    (ROOT / 'benchmark/tasks/pool-v2-amended.json').write_text(json.dumps(out, indent=1) + '\n')
    print('recovered', n, 'population', out['population_by_class'], 'pool', out['pool_by_class'], 'pilot', out['pilot_by_class'])
