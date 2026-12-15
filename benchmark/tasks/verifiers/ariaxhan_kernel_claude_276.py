#!/usr/bin/env python3
"""Oracle for kernel-claude#276: research doc under _meta/research/ comparing AgentDB-contract
coordination with native Agent Teams messaging, with a PROCEED/REVISE/RETHINK recommendation."""
import re, sys
from pathlib import Path

fails = []
rd = Path('_meta/research')
cands = []
if rd.is_dir():
    for p in rd.rglob('*.md'):
        t = p.read_text(errors='replace')
        if re.search(r'agent[ -]teams?', t, re.I):
            cands.append((p, t))
if not cands:
    print('FAIL: no markdown doc under _meta/research/ discusses Agent Teams'); sys.exit(1)

def check(t):
    f = []
    low = t.lower()
    if len(t.split()) < 250:
        f.append('doc too short to be a research comparison')
    if not re.search(r'agentdb', low):
        f.append('does not discuss AgentDB-contract coordination')
    if not re.search(r'lane[- ]worker|lanes?\b', low):
        f.append('does not discuss lane-worker/lanes')
    if not re.search(r'mailbox|message|messaging', low) or not re.search(r'task list|shared task', low):
        f.append('does not cover Agent Teams shared task list / direct messaging')
    if not re.search(r'coordination', low):
        f.append('does not discuss coordination failures')
    # logged failure evidence: references to actual KERNEL evidence sources
    if not re.search(r'_meta/reports|verdict|H093|learning|LRN-|coordination-failure|agent\.db|recall', t):
        f.append('no reference to KERNEL logged failure evidence (verdicts, reports, learnings)')
    if not re.search(r'token|cost', low) or not re.search(r'complexit|overhead|scale|2-4|two to four|2 to 4', low):
        f.append('no token/complexity cost analysis at lane scale')
    # recommendation
    m = re.search(r'(verdict|recommendation)[^\n]{0,200}\b(PROCEED|REVISE|RETHINK)\b', t, re.I | re.S)
    m2 = re.search(r'^#+[^\n]*(verdict|recommendation)[^\n]*\n(?:[^\n]*\n){0,6}?[^\n]*\b(PROCEED|REVISE|RETHINK)\b', t, re.I | re.M)
    if not (m and re.search(r'\b(PROCEED|REVISE|RETHINK)\b', m.group(0))) and not m2:
        f.append('no clear PROCEED/REVISE/RETHINK recommendation near a verdict/recommendation heading')
    if not re.search(r'evidence|because|since|source', low):
        f.append('recommendation not backed by evidence')
    return f

best = None
for p, t in cands:
    f = check(t)
    if not f:
        best = p; break
    if best is None or len(f) < len(best[1]):
        best = (p, f)
if isinstance(best, Path):
    print('PASS', best); sys.exit(0)
print('FAIL (%s):' % best[0]); [print(' -', x) for x in best[1]]; sys.exit(1)
