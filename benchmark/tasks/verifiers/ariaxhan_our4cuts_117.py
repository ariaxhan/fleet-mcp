#!/usr/bin/env python3
"""Oracle for our4cuts#117: every strip container (.scard .simg, .pcard .pimg, .stcard .stimg,
.rhero .art img) must be locked to aspect-ratio 1080/1920 and not keep a fixed height that crops."""
import re, sys
from pathlib import Path

css = Path('src/styles/site.css')
if not css.is_file():
    print('FAIL: src/styles/site.css missing'); sys.exit(1)
t = css.read_text(errors='replace')
t = re.sub(r'/\*.*?\*/', '', t, flags=re.S)
fails = []
for sel in ('.scard .simg', '.pcard .pimg', '.stcard .stimg', '.rhero .art img'):
    body = ''
    for m in re.finditer(r'([^{}]+)\{([^{}]*)\}', t):
        if sel in [s.strip() for s in m.group(1).split(',')]:
            body += m.group(2) + ';'
    if not body:
        fails.append('no rule for ' + sel); continue
    m = re.search(r'aspect-ratio\s*:\s*(\d+)\s*/\s*(\d+)', body)
    if not m or int(m.group(1)) * 1920 != int(m.group(2)) * 1080:
        fails.append('%s lacks aspect-ratio 1080/1920 (9:16)' % sel)
    if re.search(r'(?<![-\w])(?:max-)?height\s*:\s*\d+px', body):
        fails.append('%s still has a fixed pixel height that crops' % sel)
if fails:
    print('FAIL'); [print(' -', x) for x in fails]; sys.exit(1)
print('PASS')
