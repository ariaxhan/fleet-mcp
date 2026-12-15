#!/usr/bin/env python3
"""Oracle for kernel-claude#14: research-step cache protocol documented in skill/command files."""
import re, sys
from pathlib import Path

files = [p for d in ('skills', 'commands', 'agents') for p in Path(d).rglob('*.md')]
best = []
for p in files:
    t = p.read_text(errors='replace')
    if not re.search(r'cache', t, re.I):
        continue
    f = []
    # cache location under _meta
    if not re.search(r'_meta/(cache/)?research', t):
        f.append('no cache location under _meta/cache/ or _meta/research/')
    # frontmatter metadata block with query, date, ttl keys
    ls = t.splitlines()
    def has_fm(i):
        w = '\n'.join(ls[i:i + 8])
        return all(re.search(r'^\s*%s\s*:' % k, w, re.M) for k in ('query', 'date', 'ttl'))
    if not any(has_fm(i) for i in range(len(ls))):
        f.append('no cache frontmatter with query, date, ttl')
    # TTL values: 7 days for patterns, 30 days for framework docs
    if not re.search(r'\b7\s*(-|\s)?days?\b|\bttl\s*:\s*7\b', t, re.I):
        f.append('no 7 day TTL for patterns')
    if not re.search(r'\b30\s*(-|\s)?days?\b|\bttl\s*:\s*30\b', t, re.I):
        f.append('no 30 day TTL for framework docs')
    # stale handling
    if not re.search(r'stale|expired|older than|exceeds? (the )?ttl|>\s*ttl|today\s*-\s*date', t, re.I):
        f.append('no stale-entry handling')
    # cold start
    if not re.search(r'cold start|cache (is )?empty|empty cache|no cache|cache miss|missing', t, re.I):
        f.append('no cold-start / empty cache statement')
    # cache check precedes searching
    if not re.search(r'(before|prior to|first)[^\n]{0,80}(search|web)|(check|read)[^\n]{0,60}cache[^\n]{0,80}(before|then)[^\n]{0,40}search', t, re.I):
        f.append('no statement that the cache is checked before searching')
    # research step reference
    if not re.search(r'research', t, re.I):
        f.append('no research step reference')
    if not f:
        print('PASS', p); sys.exit(0)
    best.append((len(f), str(p), f))
print('FAIL: no skill/command file documents a complete research cache protocol')
if best:
    best.sort(); n, p, f = best[0]
    print('closest:', p); [print(' -', x) for x in f]
sys.exit(1)
