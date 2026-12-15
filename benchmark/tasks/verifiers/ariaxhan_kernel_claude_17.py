#!/usr/bin/env python3
"""Oracle for kernel-claude#17: declarative workflow definitions in workflows/ (feature, bugfix, refactor)
with a consistent markdown structure, referenced from CLAUDE.md and loadable by commands."""
import re, sys
from pathlib import Path

fails = []
wd = Path('workflows')
files = sorted(p for p in wd.glob('*.md')) if wd.is_dir() else []
files = [p for p in files if p.name.lower() != 'readme.md']
if not files:
    print('FAIL: workflows/ directory with markdown definitions missing'); sys.exit(1)
if len(files) < 3:
    fails.append('fewer than 3 workflow definitions: %s' % [p.name for p in files])

def has(kind):
    pats = {'feature': r'feature', 'bugfix': r'bug', 'refactor': r'refactor'}
    return any(re.search(pats[kind], p.stem, re.I) for p in files)
for k in ('feature', 'bugfix', 'refactor'):
    if not has(k):
        fails.append('no %s workflow definition' % k)

def sections(t):
    heads = {h.strip().lower() for h in re.findall(r'^#{2,3}\s+(.+?)\s*$', t, re.M)}
    fm = re.match(r'^---\n(.*?)\n---', t, re.S)
    keys = set(re.findall(r'^([A-Za-z_]+):', fm.group(1), re.M)) if fm else set()
    return heads, keys

def sig(t):
    heads, keys = sections(t)
    has_trigger = 'trigger' in keys or any(h.startswith('trigger') for h in heads)
    has_steps = any(h.startswith('step') for h in heads)
    has_fail = any('failure' in h for h in heads)
    return (has_trigger, has_steps, has_fail)

sigs = set()
for p in files:
    t = p.read_text(errors='replace')
    s = sig(t)
    sigs.add(s)
    if not all(s):
        fails.append('%s lacks trigger/steps/on-failure structure (trigger,steps,failure)=%s' % (p.name, s))
    m = re.search(r'^#{2,3}\s+steps?\b.*?\n(.*?)(?=^#{2,3}\s|\Z)', t, re.M | re.S | re.I)
    body = m.group(1) if m else ''
    n = len(re.findall(r'^\s*\d+\.\s+\S', body, re.M))
    if n < 3:
        fails.append('%s has %d numbered steps (need >=3)' % (p.name, n))
    if not re.search(r'scout|surgeon|adversary|validator|researcher|agent', body, re.I):
        fails.append('%s steps do not name KERNEL agents' % p.name)
    m = re.search(r'^#{2,3}\s+on failure.*?\n(.*?)(?=^#{2,3}\s|\Z)', t, re.M | re.S | re.I)
    if not m or not re.search(r'^\s*[-*]\s+\S', m.group(1), re.M):
        fails.append('%s has empty On Failure section' % p.name)
if len(sigs) > 1:
    fails.append('inconsistent structure across workflow files')

cl = Path('CLAUDE.md')
if not cl.is_file() or not re.search(r'workflows/', cl.read_text(errors='replace')):
    fails.append('CLAUDE.md does not reference workflows/')

loaders = [p for p in Path('commands').rglob('*.md') if re.search(r'workflows/', p.read_text(errors='replace'))] if Path('commands').is_dir() else []
if not loaders:
    fails.append('no command loads workflow definitions from workflows/')

if fails:
    print('FAIL'); [print(' -', x) for x in fails]; sys.exit(1)
print('PASS')
