#!/usr/bin/env python3
"""Oracle for our4cuts#186: /events/order raw file inputs replaced with a styled drag and drop zone
that shows the selected filename with a clear button, same input IDs, uploadCta/uploadClear copy in en/ko/es.
Static structural checks (no browser)."""
import re, sys
from pathlib import Path

fails = []
def rd(p):
    f = Path(p)
    if not f.is_file():
        fails.append('missing ' + p); return ''
    return f.read_text(errors='replace')

astro = rd('src/page-sections/EventsOrder.astro')
css = rd('src/styles/site.css')

# 1. same IDs retained as file inputs: logo, cover-your-file addon, branded/signature included logo + cover
ids = ['ev-logo', 'ev-cover', 'ev-cover-inc']
tags = {}
for t in re.findall(r'<input\b[^>]*>', astro, re.S):
    if re.search(r'type\s*=\s*"file"', t):
        m = re.search(r'\bid\s*=\s*"([^"]+)"', t)
        if m:
            tags[m.group(1)] = t
for i in ids:
    if i not in tags:
        fails.append('file input #%s missing' % i)
    elif not re.search(r'\bclass\s*=\s*"[^"]+"', tags[i]):
        fails.append('file input #%s is still a bare unstyled input' % i)

# 2. each input's own class must be visually hidden by CSS (replaced by a styled zone), and a label/zone targets it
def css_rules(cls):
    return ' '.join(m.group(1) for m in re.finditer(r'(?:^|[}\s,])[^{}]*\.%s\b[^{}]*\{([^}]*)\}' % re.escape(cls), css))
HIDE = re.compile(r'opacity\s*:\s*0|display\s*:\s*none|clip\s*:|clip-path|width\s*:\s*1px|visibility\s*:\s*hidden|left\s*:\s*-\d{3,}', re.I)
for i, t in tags.items():
    if i not in ids:
        continue
    m = re.search(r'\bclass\s*=\s*"([^"]+)"', t)
    classes = m.group(1).split() if m else []
    if not any(HIDE.search(css_rules(c)) for c in classes):
        fails.append('#%s native input is not visually replaced by CSS' % i)
    if not re.search(r'<label\b[^>]*\bfor\s*=\s*"%s"' % re.escape(i), astro):
        fails.append('#%s has no styled label/zone targeting it' % i)

# 3. a dashed drop zone style exists
if not re.search(r'dashed', css):
    fails.append('no dashed drop zone styling in site.css')

# 4. behaviour in the page script: drag and drop, filename display, clear
if not re.search(r'dragover', astro) or not re.search(r'["\']drop["\']', astro):
    fails.append('no drag and drop handling (dragover/drop) in EventsOrder.astro')
if not re.search(r'files\[0\]\.name', astro):
    fails.append('selected filename is not displayed')
if not re.search(r'value\s*=\s*(""|\'\'|null)', astro):
    fails.append('no clear handler resetting the file input value')

# 5. upload/checkout logic still wired to the same IDs
for i in ids:
    if not re.search(r'getElementById\(\s*["\']%s["\']\s*\)|querySelector\(\s*["\']#%s["\']\s*\)' % (i, i), astro):
        fails.append('upload logic no longer references #%s' % i)

# 6. copy: uploadCta + uploadClear in en/ko/es, non-empty, and used by the page
for lang in ('en', 'ko', 'es'):
    t = rd('src/content/eventsOrder/%s.ts' % lang)
    for k in ('uploadCta', 'uploadClear'):
        if not re.search(r'\b%s\s*:\s*"[^"]+"' % k, t):
            fails.append('%s.ts lacks non-empty %s' % (lang, k))
for k in ('uploadCta', 'uploadClear'):
    if not re.search(r'c\.%s\b' % k, astro):
        fails.append('page does not render %s' % k)
en = rd('src/content/eventsOrder/en.ts')
if len(re.findall(r'\buploadCta\s*:\s*string', en)) < 1 or len(re.findall(r'\buploadClear\s*:\s*string', en)) < 1:
    fails.append('EventsOrderContent interface lacks uploadCta/uploadClear')

if fails:
    print('FAIL'); [print(' -', x) for x in fails]; sys.exit(1)
print('PASS')
