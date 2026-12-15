"""Bounded real-work shadows; frontier contracts and verification remain authoritative.

No task mutations, model routing, retries, landing or automatic promotion. Reuses local-trial.
"""
import argparse
import fcntl
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import sqlite3
import re
import signal
from pathlib import Path

from . import accounts, local_trial, store, workspace

MODELS = ('qwen3.8:27b', 'daisyrose:27b')


def scope(request):
    return accounts.scope(request['ref'].split('#')[0],
                          dict(title=request['contract'], ref=request['ref'], note=request.get('source_root', '')))


def home():
    return store.HOME / 'local-shadows'


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    tmp = path.with_suffix('.tmp')
    tmp.write_text(json.dumps(value, indent=2))
    os.chmod(tmp, 0o600)
    tmp.replace(path)


def offer(task, attempt_id, cfg=None):
    """Nonblocking coverage receipt; never infer a contract from an issue."""
    try:
        write(home() / 'offers' / f'{attempt_id}.json',
              dict(ref=task['ref'], attempt=attempt_id, offered=time.time(), state='awaiting_frontier_contract'))
    except Exception:
        pass  # optional shadow collection never affects frontier dispatch


def enqueue(root, contract, paths, test, ref):
    """Frontier supplies an explicit isolated, credential-free test before its edits."""
    if ref == 'manual' or not contract.strip() or not test.strip():
        raise ValueError('shadow requires real source ref, explicit contract and test')
    if not workspace.active(scope(dict(ref=ref, contract=contract, source_root=str(root)))):
        raise ValueError('workspace hard cutoff: shadow registration is retired')
    key = hashlib.sha256(json.dumps([ref, contract, paths, test], sort_keys=True).encode()).hexdigest()[:20]
    target = home() / 'queue' / key
    target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    try:
        target.mkdir(mode=0o700)
    except FileExistsError:
        return dict(id=key, state='already_registered', path=str(target))
    try:
        # Freeze before frontier edits; cap collection so snapshots cannot exhaust disk.
        total = 0
        for base, dirs, names in os.walk(root):
            dirs[:] = [d for d in dirs if d not in local_trial.ignore_links(base, dirs)]
            for name in set(names) - local_trial.ignore_links(base, names):
                p = Path(base) / name
                if p.is_file():
                    total += p.stat().st_size
        if total > 200_000_000 or shutil.disk_usage(root).free < total + 2_000_000_000:
            raise ValueError('shadow snapshot exceeds 200MB or 2GB disk reserve')
        shutil.copytree(root, target / 'tree', ignore=local_trial.ignore_links)
        request = dict(id=key, ref=ref, contract=contract, paths=list(paths), test=test,
                       source_root=str(root), created=time.time(), state='queued',
                       snapshot_sha256=hashlib.sha256(json.dumps(local_trial.fingerprints(target / 'tree', []), sort_keys=True).encode()).hexdigest())
        write(target / 'request.json', request)
        return dict(id=key, state='queued', path=str(target))
    except Exception:
        # A partial snapshot is retained for diagnosis, never submitted as runnable work.
        write(target / 'error.json', dict(state='snapshot_failed', at=time.time()))
        raise


def resource_hold():
    # Existing bench owns serving until its current experiment ends; never displace it.
    processes = subprocess.run(['/bin/ps', '-A', '-o', 'command='], capture_output=True, text=True, timeout=5)
    if re.search(r'(?:^|\s)(?:\S*/)?llm-bench\s+run\s', processes.stdout, re.M):
        return 'llm_bench_active'
    if os.getloadavg()[0] > (os.cpu_count() or 4) * 1.5:
        return 'load_high'
    p = subprocess.run(['/usr/bin/pmset', '-g', 'therm'], capture_output=True, text=True, timeout=5)
    if any(line.strip().startswith(('CPU_Speed_Limit', 'CPU_Scheduler_Limit')) and '= 100' not in line
           for line in p.stdout.splitlines()):
        return 'thermal_pressure'
    p = subprocess.run(['/usr/bin/memory_pressure', '-Q'], capture_output=True, text=True, timeout=5)
    for line in p.stdout.splitlines():
        if 'free percentage:' in line and int(line.split(':')[-1].strip().rstrip('%')) < 15:
            return 'memory_pressure'
    return ''


def run_trial(argv, timeout):
    """Own process group: cutoff/timeouts terminate worker and its test descendants."""
    proc = subprocess.Popen(argv, cwd=Path(__file__).resolve().parent.parent,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, start_new_session=True)
    try:
        stdout, stderr = proc.communicate(timeout=timeout)
        return subprocess.CompletedProcess(argv, proc.returncode, stdout, stderr)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        proc.communicate()
        raise


def drain(limit=6):
    directory = home()
    directory.mkdir(parents=True, exist_ok=True, mode=0o700)
    with (directory / 'drain.lock').open('a') as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return dict(state='already_running')
        hold = resource_hold()
        if hold:
            write(directory / 'status.json', dict(state='deferred', reason=hold, at=time.time()))
            return dict(state='deferred', reason=hold)
        today = time.strftime('%Y-%m-%d')
        requests = sorted((directory / 'queue').glob('*/request.json'))
        spent = sum(json.loads(p.read_text()).get('day') == today for p in requests)
        for path in requests:
            request = json.loads(path.read_text())
            if request['state'] != 'queued' or spent >= limit:
                continue
            if not workspace.active(scope(request)):
                request.update(state='retired', reason='workspace_cutoff')
                write(path, request)
                continue
            request.update(state='running', day=today)
            write(path, request)  # crash consumes the rep; never quality retry
            spent += 1
            for model in MODELS:
                if not workspace.active(scope(request)):
                    write(path.parent / (model.split(':')[0] + '.json'), dict(model=model, result='resource_censored', reason='workspace_cutoff'))
                    continue
                hold = resource_hold()
                if hold:
                    write(path.parent / (model.split(':')[0] + '.json'), dict(model=model, result='resource_censored', reason=hold))
                    continue
                started = time.time()
                try:
                    cutoff = workspace.cutoff(scope(request))
                    timeout = min(780, max(0.01, cutoff - time.time())) if cutoff else 780
                    proc = run_trial([sys.executable, '-m', 'runner', 'local-trial',
                        '--root', str(path.parent / 'tree'), '--contract', request['contract'],
                        '--test', request['test'], '--ref', request['ref'], '--model', model,
                        *[x for rel in request['paths'] for x in ('--path', rel)]], timeout)
                    result = json.loads(proc.stdout)
                except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
                    result = dict(result='infrastructure_error', error=str(exc))
                result.update(model=model, ref=request['ref'], wall_s=round(time.time() - started, 3))
                write(path.parent / (model.split(':')[0] + '.json'), result)
            request['state'] = 'collected'
            write(path, request)
            break  # one paired brief/tick; scheduler timeout can cover the whole pair
        result = report()
        write(directory / 'status.json', result)
        return result


def report():
    result = dict(state='shadow_only', at=time.time(), queued=0, collected=0, running=0,
                  retired=0, offers=0, models={}, comparisons=[])
    result['offers'] = len(list((home() / 'offers').glob('*.json')))
    for path in (home() / 'queue').glob('*/request.json'):
        request = json.loads(path.read_text())
        result['queued'] += request['state'] == 'queued'
        for state, key in (('collected', 'collected'), ('running', 'running'), ('retired', 'retired')):
            result[key] += request['state'] == state
        frontier = None
        try:
            with sqlite3.connect(f'file:{store.HOME / "runner.sqlite"}?mode=ro', uri=True) as db:
                frontier = db.execute('SELECT a.outcome FROM attempts a JOIN tasks t ON t.id=a.task_id '
                                      'WHERE t.ref=? ORDER BY a.id DESC LIMIT 1', (request['ref'],)).fetchone()
        except sqlite3.Error:
            pass
        comparison = dict(id=request['id'], ref=request['ref'], state=request['state'],
                          frontier_outcome=frontier[0] if frontier else None, local={})
        result['comparisons'].append(comparison)
        for model in MODELS:
            receipt = path.parent / (model.split(':')[0] + '.json')
            if not receipt.exists():
                continue
            row = json.loads(receipt.read_text())
            comparison['local'][model] = dict(result=row['result'], gate=row.get('verification'),
                                              wall_s=row.get('wall_s'), receipt=str(receipt))
            stats = result['models'].setdefault(model, dict(collected=0, gate_passed=0, gate_failed=0,
                                                            ungraded=0, verified=0, failed=0, censored=0))
            if row['result'] in ('resource_censored', 'infrastructure_error', 'worker_failed', 'timed_out', 'already_passing') or str(row.get('test', '')).startswith('resource-censored:'):
                stats['censored'] += 1
                continue
            stats['collected'] += 1
            stats['gate_passed'] += row.get('verification') == 'gate_passed'
            stats['gate_failed'] += (row.get('verification') == 'gate_failed' or
                                     (row['result'] == 'verified' and row.get('protected_unchanged') is False) or
                                     (row['result'] == 'escalated' and row.get('model_tokens', 0) > 0))
            adjudication = path.parent / (model.split(':')[0] + '.review.json')
            verdict = json.loads(adjudication.read_text()) if adjudication.exists() else {}
            grade = verdict.get('verdict') if verdict.get('evidence') else None
            stats[grade if grade in ('verified', 'failed') else 'ungraded'] += 1
    for stats in result['models'].values():
        n = stats['verified'] + stats['failed']
        stats['verified_success_rate'] = stats['verified'] / n if n else None
        gates = stats['gate_passed'] + stats['gate_failed']
        stats['gate_success_rate'] = stats['gate_passed'] / gates if gates else None
    return result


def main(argv=None):
    p = argparse.ArgumentParser(prog='runner local-shadow')
    p.add_argument('command', choices=('drain', 'report'))
    p.add_argument('--daily-limit', type=int, default=6)
    args = p.parse_args(argv)
    if not 1 <= args.daily_limit <= 24:
        p.error('daily-limit must be 1..24')
    print(json.dumps(drain(args.daily_limit) if args.command == 'drain' else report(), indent=2))
    return 0
