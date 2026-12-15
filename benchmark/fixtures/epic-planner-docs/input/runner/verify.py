"""Read-only candidate-result preflight; completion remains the daemon's job."""
import argparse
import json
import sqlite3
from contextlib import closing
from pathlib import Path

from . import agent, loop, store, workspace


def read_attempt(attempt_id):
    path = (store.HOME / 'runner.sqlite').resolve()
    with closing(sqlite3.connect(path.as_uri() + '?mode=ro', uri=True)) as db:
        db.row_factory = sqlite3.Row
        attempt = db.execute('SELECT * FROM attempts WHERE id=?', (attempt_id,)).fetchone()
        if attempt is None:
            raise ValueError('attempt does not exist')
        task = db.execute('SELECT * FROM tasks WHERE id=?', (attempt['task_id'],)).fetchone()
        if task is None:
            raise ValueError('attempt task does not exist')
        return dict(task), dict(attempt)


def preflight(attempt_id, result_file):
    task, attempt = read_attempt(attempt_id)
    registered = workspace.call(task['repo'], 'checkout', task['repo'])
    if not registered or not Path(registered).is_dir():
        raise ValueError('task has no registered canonical workspace checkout')
    raw = json.loads(Path(result_file).read_text())
    if not isinstance(raw, dict) or raw.get('done') is not True:
        raise ValueError('candidate must be one final-result JSON object with done=true')
    result = agent.parse_result(result_file, '')
    if result is None:
        raise ValueError('candidate is not a parseable runner final result')
    why = loop.verify(task, result, Path(registered), since=attempt['started'])
    return dict(outcome='FAIL' if why else 'PASS', attempt=attempt_id, task=task['ref'],
                since=attempt['started'], reason=why, completion=False)


def main(argv=None):
    parser = argparse.ArgumentParser(prog='runner verify', description=__doc__)
    parser.add_argument('--attempt', required=True, type=int)
    parser.add_argument('--result', required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        receipt = preflight(args.attempt, args.result)
    except (OSError, ValueError, KeyError, TypeError, sqlite3.Error, loop.VerificationToolError) as error:
        receipt = dict(outcome='TOOL_ERROR', attempt=args.attempt, reason=str(error), completion=False)
    print(json.dumps(receipt))
    return {'PASS': 0, 'FAIL': 1, 'TOOL_ERROR': 2}[receipt['outcome']]
