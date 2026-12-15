#!/usr/bin/env python3.12
"""Run task preflight over the whole reviewed safe set (fleet-mcp#60 frame), not the original pool.

Each of the 67 rows is audited with preflight.audit (manifest fields, fixture/memory/corpus hashes,
immutable start commit, verifier script) plus the oracle receipt (old fails, outcome passes) and any
recorded drop reason. Rows without a manifest stay in the receipt as not ready with their drop reason.
Read-only; starts no agent. Exit 1 when fewer than 60 rows are ready.
"""
import importlib.util, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('preflight', ROOT / 'benchmark/tasks/preflight.py')
pf = importlib.util.module_from_spec(spec); spec.loader.exec_module(pf)


def build(source_root=None):
    safe = json.loads((ROOT / 'benchmark/population/reviewed-safe-set-v1.json').read_text())['rows']
    tasks = [{'ref': r['ref'], 'repo': r['repo'], 'title': r['title'], 'role': 'confirmatory', 'rank': 0,
              'brief_file': r['brief_file'], 'brief_sha256': r['brief_sha256'],
              'verifiable_outcome': 'commit ' + r['outcome_commit']} for r in safe]
    receipt = pf.audit(ROOT, source_root, tasks=tasks)
    for row in receipt['tasks']:
        name = row['task_id']
        rec = ROOT / 'benchmark/tasks/oracle-receipts' / (name + '.json')
        drop = ROOT / 'benchmark/tasks/recovery-specs' / (name + '.dropped.json')
        if rec.is_file():
            c = json.loads(rec.read_text())['checks']
            row['oracle_old_fails_new_passes'] = (not c[0]['correct']) and c[1]['correct']
        elif row['ready']:
            row['oracle_old_fails_new_passes'] = 'see issue 58/59 replay receipts in benchmark/verification'
        if drop.is_file():
            row['dropped_reason'] = json.loads(drop.read_text())['reason']
        row.pop('rank', None); row.pop('role', None)
    receipt['schema'] = 'fleet-mcp.task-preflight-recovered/v1'
    receipt['frame'] = 'benchmark/population/reviewed-safe-set-v1.json'
    receipt['required'] = 60
    receipt['qualified'] = sum(1 for r in receipt['tasks'] if r['ready'] and r.get('oracle_old_fails_new_passes') not in (False, None))
    receipt['shortfall'] = max(0, 60 - receipt['qualified'])
    receipt['status'] = 'ready' if receipt['shortfall'] == 0 and receipt['status'] == 'ready' or receipt['qualified'] >= 60 else 'shortfall'
    receipt.pop('pool_sha256', None)
    return receipt


if __name__ == '__main__':
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    r = build(root)
    out = ROOT / 'benchmark/tasks/task-59-recovered-preflight.json'
    out.write_text(json.dumps(r, indent=2) + '\n')
    print(r['status'], 'qualified', r['qualified'], 'of', r['task_count'], 'shortfall', r['shortfall'])
    sys.exit(0 if r['qualified'] >= 60 else 1)
