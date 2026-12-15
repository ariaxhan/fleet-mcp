#!/usr/bin/env python3
"""Drop committed run files into the archive inbox for the sweep: python3 scripts/archive/feed_runs.py [--root R] [runs_dir].
Maps benchmark/data/runs/<run>/attempt-<n>/<file> to inbox/<run>/<kind>/a<n>__<file>. Idempotent: a file already
dropped (pending or in inbox/.ingested) is skipped. Copies, never moves; the repo stays the source.
An attempt with events.jsonl but no tool-events.jsonl (every confirmatory run) gets a tool log derived by the
same filter the pilot files match: the raw event lines whose item is not an agent message or reasoning. It is
named tool-events.derived-from-events.jsonl so it is never mistaken for a separately captured log."""
import argparse, json, os
from pathlib import Path

KIND = {'events.jsonl': 'raw-transcript', 'record.json': 'measurement', 'tool-events.jsonl': 'tool-log',
        'server-stdout.log': 'server-log', 'server-stderr.log': 'server-log'}

def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument('--root', default=os.environ.get('FLEET_ARCHIVE_ROOT',
                   str(Path.home() / 'Library/Application Support/fleet-mcp-archive')))
    p.add_argument('runs', nargs='?', default='benchmark/data/runs')
    a = p.parse_args(argv)
    inbox = Path(a.root) / 'inbox'; done = inbox / '.ingested'
    added = 0
    for ev in sorted(Path(a.runs).glob('R*/attempt-*/events.jsonl')):
        if (ev.parent / 'tool-events.jsonl').exists(): continue
        lines = [l for l in ev.read_text().splitlines()
                 if l.strip() and json.loads(l).get('item', {}).get('type') not in (None, 'agent_message', 'reasoning')]
        added += drop(inbox, done, ev.parent.parent.name, ev.parent.name.removeprefix('attempt-'), 'tool-log',
                      'tool-events.derived-from-events.jsonl', ''.join(l + '\n' for l in lines).encode())
    for f in sorted(Path(a.runs).glob('R*/attempt-*/*')):
        if not f.is_file(): continue
        run, n = f.parent.parent.name, f.parent.name.removeprefix('attempt-')
        added += drop(inbox, done, run, n, KIND.get(f.name, 'outcome-artifact'), f.name, f.read_bytes())
    print(f'dropped {added}')


def drop(inbox, done, run, n, kind, fname, data):
    name = f'a{n}__{fname}'
    dest = inbox / run / kind / name
    if dest.exists() or (done / f'{run}__{kind}__{name}').exists(): return 0
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_name('.' + name); tmp.write_bytes(data); os.replace(tmp, dest)
    return 1

if __name__ == '__main__':
    main()
