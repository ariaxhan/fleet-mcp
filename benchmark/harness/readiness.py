#!/usr/bin/env python3
"""Hash preregistration inputs and audit tasks without launching an agent.

Exit 1 is an incomplete-input receipt, never permission to freeze. The freeze and
remote chronology belong to issue #33. Tests and operational probes are recorded
separately so a passing regression suite cannot stand in for executable tasks.
"""
import argparse
import datetime
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]


def receipt():
    # Amendment C: the frame is the 60 drawn tasks of pool-v2-amended.json (fleet-mcp#61), audited with
    # the same preflight.audit used by preflight_recovered.py, with no live source store required here.
    spec = importlib.util.spec_from_file_location('task_preflight', ROOT / 'benchmark/tasks/preflight.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    pool = json.loads((ROOT / 'benchmark/tasks/pool-v2-amended.json').read_text())['tasks']
    tasks = module.audit(root=ROOT, tasks=[dict(t) for t in pool])
    paths = set()
    for pattern in ('benchmark/harness/*.py', 'benchmark/harness/*.mjs',
                    'benchmark/harness/*.json', 'benchmark/harness/*methods.md',
                    'benchmark/tasks/*.json', 'benchmark/tasks/oracle-receipts/*.json', 'benchmark/tasks/recovery-specs/*.json', 'benchmark/tasks/manifests/*.json',
                    'benchmark/tasks/verifiers/*.py', 'benchmark/fixtures/**/*',
                    'benchmark/data/plan.json', 'benchmark/data/run-id-mapping.json',
                    'benchmark/data/run-dispositions.json', 'benchmark/data/ledger.md',
                    'benchmark/data/expected-runs.jsonl', 'benchmark/tasks/*.py',
                    'benchmark/verification/issue-58-cold-reset.json',
                    'benchmark/verification/issue-58-task-surface.json',
                    'package-lock.json', 'wrangler.toml'):
        paths.update(p for p in ROOT.glob(pattern) if p.is_file())
    hashes = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in sorted(paths)}
    tag = subprocess.run(['git', 'show-ref', '--verify', '--quiet', 'refs/tags/bench-prereg-v1'],
                         cwd=ROOT, check=False).returncode == 0
    return {'schema': 'fleet-mcp.freeze-input-readiness/v1',
            'observed_at': datetime.datetime.now(datetime.timezone.utc).isoformat(),
            'source_head': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
            'scope': 'personal-project corpus only',
            'status': 'task-inputs-ready' if tasks['status'] == 'ready' else 'not-ready',
            'task_count': tasks['task_count'], 'executable_task_count': tasks['ready_count'],
            'missing_task_ids': [row['task_id'] for row in tasks['tasks'] if not row['ready']],
            'hashes': hashes, 'bench_prereg_v1_exists': tag,
            'authority': 'Input audit only. This command neither registers nor authorizes a benchmark run.',
            'command': 'python3.12 benchmark/harness/readiness.py --output benchmark/verification/issue-58-readiness.json'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    result = receipt()
    text = json.dumps(result, indent=2, sort_keys=True) + '\n'
    if args.output:
        args.output.write_text(text)
    else:
        print(text, end='')
    return 0 if result['status'] == 'task-inputs-ready' else 1


if __name__ == '__main__':
    raise SystemExit(main())
