#!/usr/bin/env python3
"""Oracle for our4cuts#198: the Basic/Premium kit thumbnail on /restaurants/#plans is 150x190."""
import re, sys
from pathlib import Path

fails = []
css = Path('src/styles/site.css').read_text(errors='replace')
m = re.search(r'\.hwimg\s*\{([^}]*)\}', css)
if not m:
    fails.append('no .hwimg rule')
else:
    w = re.search(r'(?<![-\w])width\s*:\s*(\d+)px', m.group(1))
    h = re.search(r'(?<![-\w])height\s*:\s*(\d+)px', m.group(1))
    if not (w and h and (int(w.group(1)), int(h.group(1))) == (150, 190)):
        fails.append('.hwimg css is not 150x190: %s' % (m.group(1).strip()[:120]))
a = Path('src/page-sections/Restaurants.astro').read_text(errors='replace')
im = re.search(r'<img[^>]*class="hwimg"[^>]*>', a)
if not im:
    fails.append('hwimg img missing in Restaurants.astro')
else:
    tag = im.group(0)
    if not (re.search(r'\bwidth="150"', tag) and re.search(r'\bheight="190"', tag)):
        fails.append('hwimg img attributes are not width=150 height=190')
if fails:
    print('FAIL'); [print(' -', x) for x in fails]; sys.exit(1)
print('PASS')
