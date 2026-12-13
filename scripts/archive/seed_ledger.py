#!/usr/bin/env python3
"""Seed the expected-run ledger from a benchmark ledger.md table (rows R### | role | rank | task | arm | repeat | status).
Append-only and idempotent: runs already present are skipped, never changed."""
import hashlib, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import fleet_archive as fa

REQUIRED = ['raw-transcript', 'redacted-transcript', 'redaction-manifest', 'tool-log', 'server-log',
            'measurement', 'outcome-artifact']

def main(root, ledger):
    text = Path(ledger).read_text()
    a = fa.Archive(root)
    have = {r['run'] for r in a.rows('expected-runs.jsonl')}
    added = 0
    for line in text.splitlines():
        c = [x.strip() for x in line.strip().strip('|').split('|')]
        if len(c) == 7 and re.fullmatch(r'R\d+', c[0]):
            if c[0] in have: continue
            a.expect(c[0], c[4], c[1], REQUIRED, {'task': c[3], 'task_rank': c[2], 'repeat': c[5],
                     'source_ledger_sha256': hashlib.sha256(text.encode()).hexdigest()})
            added += 1
    print(f'added {added}, total {len(have) + added}')

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
