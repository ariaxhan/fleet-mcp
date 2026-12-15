#!/usr/bin/env python3
"""Read-only executable-input audit. Never starts an agent or resets a store."""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REQUIRED = ('task_id', 'repo', 'role', 'max_attempts', 'treatment_corpus', 'start_commit', 'fixtures', 'fixtures_sha256', 'memory_snapshot',
            'memory_sha256', 'treatment_corpus_sha256', 'brief',
            'treatment_prompt_delta', 'timeout_s', 'verifier_argv')


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tree_digest(path):
    result = hashlib.sha256()
    for directory, children, files in os.walk(path):
        children.sort()
        for name in sorted(files):
            item = Path(directory) / name
            result.update(str(item.relative_to(path)).encode() + b'\0')
            result.update(digest(item).encode() + b'\0')
    return result.hexdigest()


def git(repo, *args):
    result = subprocess.run(['git', '-C', str(repo), *args], capture_output=True,
                            text=True, timeout=30)
    return result.stdout.strip() if result.returncode == 0 else None


def audit(root=ROOT, source_root=None, tasks=None):
    pool_path = root / 'benchmark/tasks/pool.json'
    pool = json.loads(pool_path.read_text())
    rows = []
    for task in pool['tasks'] if tasks is None else tasks:
        brief_path = root / task['brief_file']
        brief_ok = brief_path.is_file() and digest(brief_path) == task['brief_sha256']
        task_id = task['ref'].replace('/', '_').replace('#', '-')
        manifest_path = root / 'benchmark/tasks/manifests' / (task_id + '.json')
        manifest = json.loads(manifest_path.read_text()) if manifest_path.is_file() else {}
        missing = [key for key in REQUIRED if not manifest.get(key)]
        failures = []
        if not brief_ok:
            failures.append('shared brief missing or hash mismatch')
        if manifest and manifest.get('brief') != brief_path.read_text():
            failures.append('manifest brief differs from frozen shared brief')
        if manifest.get('timeout_s') and (not isinstance(manifest['timeout_s'], int) or manifest['timeout_s'] <= 0):
            failures.append('timeout_s must be a positive integer')
        if manifest.get('verifier_argv') and (not isinstance(manifest['verifier_argv'], list) or not all(isinstance(x, str) for x in manifest['verifier_argv'])):
            failures.append('verifier_argv must be an argument array')
        for path_key, hash_key in [('fixtures', 'fixtures_sha256'), ('memory_snapshot', 'memory_sha256'), ('treatment_corpus', 'treatment_corpus_sha256')]:
            if manifest.get(path_key):
                snapshot = Path(manifest[path_key])
                if not snapshot.is_absolute():
                    snapshot = root / snapshot
                if not snapshot.is_dir() or tree_digest(snapshot) != manifest.get(hash_key):
                    failures.append(path_key + ' missing or hash mismatch')
        if manifest.get('repo') and manifest.get('start_commit'):
            resolved = git(manifest['repo'], 'rev-parse', '--verify', manifest['start_commit'] + '^{commit}')
            if resolved != manifest['start_commit']:
                failures.append('start_commit does not resolve in declared source repo')
        if manifest.get('verifier_argv'):
            argv = manifest['verifier_argv']
            if isinstance(argv, list) and argv and isinstance(argv[0], str) and not shutil.which(argv[0]):
                failures.append('verifier executable missing')
            if isinstance(argv, list) and len(argv) > 1 and isinstance(argv[1], str) and argv[1].endswith('.py'):
                script = Path(argv[1].replace('{harness_root}', str(root)))
                if not script.is_absolute():
                    script = root / script
                if not script.is_file():
                    failures.append('verifier script missing')
        if manifest.get('start_commit') and not re.fullmatch(r'[0-9a-f]{40}', manifest['start_commit']):
            failures.append('start_commit must be immutable full SHA')
        outcome = re.search(r'commit ([0-9a-f]{7,40})', task['verifiable_outcome'])
        source = None
        if source_root and outcome:
            name = task['repo'].split('/')[1]
            repo = source_root.parent if name == 'Vaults' else source_root / name
            commit = git(repo, 'rev-parse', '--verify', outcome.group(1) + '^{commit}')
            source = {'repo': task['repo'], 'outcome_commit': commit,
                      'outcome_tree': git(repo, 'rev-parse', commit + '^{tree}') if commit else None,
                      'parent_candidate': git(repo, 'rev-parse', commit + '^') if commit else None,
                      'parent_is_proven_pre_task': False,
                      'note': 'Outcome parent is only a recovery candidate. It is not evidence of the original starting state.'}
        title = task['title'].lower()
        risks = []
        for label, pattern in [('identity_or_voice', r'login|creds|instagram|email sending'),
                               ('destructive_host_state', r'disk|offload|background runtimes'),
                               ('external_device', r'testflight|on device'),
                               ('live_control_plane', r'unowned|unblock|self-heal|live firing|dispatch')]:
            if re.search(pattern, title):
                risks.append(label)
        rows.append({'task_id': task_id, 'ref': task['ref'], 'role': task['role'],
                     'rank': task['rank'], 'brief_sha256': task['brief_sha256'],
                     'brief_hash_verified': brief_ok, 'manifest_exists': bool(manifest),
                     'missing_inputs': missing, 'validation_failures': failures,
                     'risk_markers_from_title': risks, 'source_history': source,
                     'ready': not missing and not failures})
    return {'schema': 'fleet-mcp.task-preflight/v1', 'pool_sha256': digest(pool_path),
            'status': 'ready' if all(row['ready'] for row in rows) else 'not-ready',
            'task_count': len(rows), 'ready_count': sum(row['ready'] for row in rows),
            'agent_arms_started': 0, 'source_history_checks_read_blobs': False,
            'baseline_policy': 'New documented clean memory shared by arms; treatment corpus may contain only pre-task inputs.',
            'local_shadow': {'eligible': False, 'reason': 'No existing isolated failing acceptance test for historical snapshot recovery; source-history checks require external canonical checkouts.'},
            'tasks': rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root', type=Path, help='Personal canonical CodingVault directory, optional object-only checks')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    receipt = audit(source_root=args.source_root)
    text = json.dumps(receipt, indent=2) + '\n'
    if args.output:
        args.output.write_text(text)
    else:
        print(text, end='')
    return 0 if receipt['status'] == 'ready' else 1


if __name__ == '__main__':
    raise SystemExit(main())
