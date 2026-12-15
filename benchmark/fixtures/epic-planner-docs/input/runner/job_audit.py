"""Read-only #1168 census. Runs are history, never additional scheduled jobs.

python3.12 -m runner.job_audit > /tmp/jobs-audit.json
Exit 1 means the last 24 hours are not proven healthy; never runs a job to make it green.
"""
import collections
import datetime
import json
import sqlite3
import subprocess
import time
from pathlib import Path

from . import schedules, store, workspace


def overdue(job, last, now):
    if job.get('daemon'):
        return False
    grace = job.get('timeout_s', 60) + schedules.CATCH_UP_S
    if 'every_s' in job:
        return now - last['started'] > job['every_s'] + grace
    # One full week covers every calendar shape supported by this runner.
    minute = datetime.datetime.fromtimestamp(now - grace).replace(second=0, microsecond=0)
    for offset in range(8 * 24 * 60):
        at = minute - datetime.timedelta(minutes=offset)
        for slot in job.get('at', []):
            if all(slot.get(k, value) == value for k, value in (
                    ('hour', at.hour), ('minute', at.minute), ('weekday', (at.weekday() + 1) % 7))):
                return last['started'] < at.timestamp()
    return False


def census(db, jobs, now):
    names = [j['name'] for j in jobs]
    configured = {j['name']: j for j in jobs}
    duplicates = sorted(n for n, count in collections.Counter(names).items() if count > 1)
    runs = [dict(r) for r in db.execute('SELECT * FROM runs ORDER BY id DESC')]
    by_name = collections.defaultdict(list)
    for r in runs:
        by_name[r['name']].append(r)
    inventory = []
    for name, job in configured.items():
        history = by_name[name]
        last = history[0] if history else None
        if name in duplicates:
            state = 'duplicate'
        elif not last:
            state = 'unknown'
        elif last['ended'] is None:
            state = 'live' if last['pid'] and schedules.alive(last['pid']) else 'failing'
        else:
            state = 'live' if last['rc'] == 0 else 'failing'
            if state == 'live' and overdue(job, last, now):
                state = 'stale'
        inventory.append({'name': name, 'classification': state, 'definition': job,
                          'last_run': last, 'runs': len(history)})
    failures = [r for r in runs if r['name'] in configured and r['ended'] is not None
                and r['ended'] >= now - 86400 and r['rc'] != 0]
    displayed = [{**r, 'classification': 'stale' if r['name'] not in configured else
                  ('live' if r['ended'] is None or r['rc'] == 0 else 'failing'),
                  'reason': 'execution history; retained, not a duplicate schedule'} for r in runs[:200]]
    return {'observed_at': now, 'window_start': now - 86400, 'window_hours': 24,
            'why_200': 'office_summary._runner selects the latest 200 runs; browse.jobs labels each execution a job.',
            'displayed_runs': displayed, 'schedule_count': len(configured), 'schedules': inventory,
            'duplicate_schedule_names': duplicates,
            'retired_history': sorted(set(by_name) - set(configured)), 'failures_24h': failures,
            'runner_healthy_24h': not failures and not duplicates and bool(inventory)
            and all(j['classification'] == 'live' for j in inventory)}


def audit():
    now = time.time()
    path = store.HOME / 'runner.sqlite'
    db = sqlite3.connect(f'file:{path}?mode=ro', uri=True, timeout=10)
    db.row_factory = sqlite3.Row
    try:
        result = census(db, json.loads(schedules.FILE.read_text()) + workspace.collect('SCHEDULES'), now)
    finally:
        db.close()
    root = Path.home() / 'Developer/Vaults'
    proc = subprocess.run([str(root / '_meta/services/jobs/jobctl'), 'status', '--json'],
                          capture_output=True, text=True, timeout=30)
    if proc.returncode not in (0, 1):
        raise RuntimeError(f'jobctl status failed: {proc.stderr[:300]}')
    result['jobctl'] = json.loads(proc.stdout)
    active = {r['job'] for r in result['jobctl']['jobs'] if r['state'] != 'OFF'}
    active.update('com.nexus.' + j['name'] for j in result['schedules'])
    failures, malformed = [], []
    path = schedules.RECEIPTS
    with path.open() as stream:
        for number, line in enumerate(stream, 1):
            try:
                row = json.loads(line)
                at = datetime.datetime.fromisoformat(row['started'].replace('Z', '+00:00')).timestamp()
            except (ValueError, KeyError, TypeError):
                malformed.append(number)
                continue
            if row.get('job') in active and now - 86400 <= at <= now and (
                    row.get('rc') != 0 or row.get('ok') is False or row.get('proof_ok') is False):
                # Error tails can contain private mail or meeting content. Keep only receipt identity.
                failures.append({k: row.get(k) for k in ('job', 'started', 'rc', 'ok', 'proof_ok')})
    result['receipt_failures_24h'] = failures
    result['malformed_receipt_lines'] = malformed
    definitions = [schedules.FILE, root / '_meta/services/jobs/registry.jsonl']
    definitions += [Path(w.__file__) for w in workspace.load() if getattr(w, 'SCHEDULES', None)]
    result['definitions_stable_since'] = max(p.stat().st_mtime for p in definitions)
    result['definitions_observed_24h'] = now - result['definitions_stable_since'] >= 86400
    result['healthy_24h'] = (result['runner_healthy_24h'] and not failures and not malformed
                            and result['definitions_observed_24h'] and bool(active)
                            and all(r['state'] in ('OK', 'OFF') for r in result['jobctl']['jobs']))
    return result


if __name__ == '__main__':
    result = audit()
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result['healthy_24h'] else 1)
