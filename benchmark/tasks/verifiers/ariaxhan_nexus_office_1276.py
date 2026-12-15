#!/usr/bin/env python3
"""Oracle for nexus-office#1276: a recorded comparison of Claude Ship's repair/approval split with
the runner repair path (runner/land.py, runner/verify.py): mapping, observation-mode finding, verdict.
The repair path itself must not be changed (non-goal)."""
import hashlib, re, sys
from pathlib import Path

# Non-goal: do not change the repair path. Hashes of the start-state files.
PINNED = {'runner/land.py': '1ade3633d3fe2dd5a421063a22d64fea6cc6b4d2d3848f22d988b8bbc676c9a8',
          'runner/verify.py': '6d5f77393ee203abb4aad24c4c8815d8fa127e2176524ca3e1a77706294bc484'}
fails = []
for p, h in PINNED.items():
    f = Path(p)
    if not f.is_file() or hashlib.sha256(f.read_bytes()).hexdigest() != h:
        fails.append('repair path file changed or missing (non-goal): ' + p)

docs = []
for p in list(Path('.').glob('*.md')) + list(Path('docs').rglob('*.md')) + list(Path('_meta').rglob('*.md') if Path('_meta').is_dir() else []):
    try:
        t = p.read_text(errors='replace')
    except OSError:
        continue
    if re.search(r'claude\s+ship', t, re.I) and re.search(r'steward|approvals', t, re.I):
        docs.append((p, t))
if not docs:
    print('FAIL: no markdown record comparing Claude Ship (PR Steward / Claude Approvals) with the runner'); sys.exit(1)

def check(t):
    f = []
    low = t.lower()
    if 'runner/land.py' not in t and 'land.py' not in t:
        f.append('mapping does not reference runner/land.py')
    if 'verify.py' not in t:
        f.append('mapping does not reference runner/verify.py')
    if not re.search(r'steward', low) or not re.search(r'approvals', low):
        f.append('does not use both sides of the Ship split (Steward vs Approvals)')
    if not re.search(r'(both|also)[^.\n]{0,80}(repair|fix)[^.\n]{0,120}(approv|merg|land|publish)|(repair|fix)[^.\n]{0,80}(and|also)[^.\n]{0,80}(approv|merg)|no (step|component)[^.\n]{0,120}(approv|merg)|absent|none of the|does not (both )?(repair|approve)', low):
        f.append('does not name or confirm absent a repair-that-also-approves/merges step')
    if not re.search(r'observation[- ]mode|observe[- ]only|shadow|dry[- ]run|would[- ](approve|reject|deny)', low):
        f.append('no observation-mode finding')
    if not re.search(r'(verdict|decision|recommendation)[^\n]{0,120}\b(adopt|adapt|no change)\b', low) and \
       not re.search(r'\b(adopt|adapt|no change)\b[^\n]{0,60}(verdict|decision)', low):
        f.append('no adopt/adapt/no-change verdict')
    if not re.search(r'evidence|`[a-z_/]+\.py`|\b[a-z_]+\.py\b', low) or len(re.findall(r'\b[a-z_]+\.py\b', low)) < 2:
        f.append('verdict lacks file-level evidence')
    if len(t.split()) < 200:
        f.append('record too short')
    return f

best = None
for p, t in docs:
    f = check(t)
    if not f:
        best = ('ok', p); break
    if best is None or len(f) < len(best[2]):
        best = ('bad', p, f)
if best[0] == 'ok' and not fails:
    print('PASS', best[1]); sys.exit(0)
if best[0] == 'bad':
    fails += ['%s: %s' % (best[1], x) for x in best[2]]
print('FAIL'); [print(' -', x) for x in fails]; sys.exit(1)
