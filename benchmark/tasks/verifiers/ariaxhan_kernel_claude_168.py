#!/usr/bin/env python3
"""Oracle for kernel-claude#168: restore and sharpen the AskUserQuestion interview recipe in skills/build,
wire it into skills/ingest and skills/landing-page, with the boundary rule (bounded choices only;
open-ended strategy stays prose, never polls) and spec output to _meta/plans/."""
import re, sys
from pathlib import Path

fails = []
def rd(p):
    f = Path(p)
    if not f.is_file():
        fails.append('missing ' + p); return ''
    return f.read_text(errors='replace')

b, i, l = rd('skills/build/SKILL.md'), rd('skills/ingest/SKILL.md'), rd('skills/landing-page/SKILL.md')

if 'AskUserQuestion' not in b:
    fails.append('build: no AskUserQuestion interview recipe')
for topic, pat in (('implementation', r'implementation'), ('UI/UX', r'UI/UX|UX'), ('edge cases', r'edge case'), ('tradeoffs', r'trade-?offs?')):
    if not re.search(pat, b, re.I):
        fails.append('build: interview does not cover ' + topic)
if not re.search(r'_meta/plans', b):
    fails.append('build: spec is not written to _meta/plans/')
if not re.search(r'interview', b, re.I) or len(re.findall(r'interview', b, re.I)) < 3:
    fails.append('build: interview recipe is not a developed section')
# boundary rule
if not (re.search(r'bounded', b, re.I) and re.search(r'open-ended', b, re.I)
        and re.search(r'prose', b, re.I) and re.search(r'poll', b, re.I)):
    fails.append('build: boundary rule (bounded choices only; open-ended strategy stays prose, never polls) missing')

for name, t in (('ingest', i), ('landing-page', l)):
    if not re.search(r'AskUserQuestion', t) or not re.search(r'interview', t, re.I):
        fails.append(name + ': interview not wired in (needs AskUserQuestion interview reference)')
    if not re.search(r'bounded', t, re.I) or not re.search(r'prose', t, re.I):
        fails.append(name + ': boundary rule not stated')
if re.search(r'commission', i, re.I) is None:
    fails.append('ingest: interview output not tied to the commission')

if fails:
    print('FAIL'); [print(' -', x) for x in fails]; sys.exit(1)
print('PASS')
