#!/usr/bin/env python3
"""Drop committed run files into the archive inbox for the sweep: python3 scripts/archive/feed_runs.py [--root R] [runs_dir].
Maps benchmark/data/runs/<run>/attempt-<n>/<file> to inbox/<run>/<kind>/a<n>__<file>. Idempotent: a file already
dropped (pending or in inbox/.ingested) is skipped. Copies, never moves; the repo stays the source."""
import argparse, os, shutil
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
    for f in sorted(Path(a.runs).glob('R*/attempt-*/*')):
        if not f.is_file(): continue
        run, n = f.parent.parent.name, f.parent.name.removeprefix('attempt-')
        kind = KIND.get(f.name, 'outcome-artifact')
        name = f'a{n}__{f.name}'
        dest = inbox / run / kind / name
        if dest.exists() or (done / f'{run}__{kind}__{name}').exists(): continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(f, dest.with_name('.' + name)); os.replace(dest.with_name('.' + name), dest)
        added += 1
    print(f'dropped {added}')

if __name__ == '__main__':
    main()
