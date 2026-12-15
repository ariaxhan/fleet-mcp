#!/usr/bin/env python3
"""Oracle for our4cuts#36: dead references to the retired church frame engine (the legacy frames.js
engine / functions/api/admin/frames.js endpoint, retired once /v/church moved to the modern pipeline)
are gone from live source (functions/, public/ except vendor, src/). Live files must still parse.
Historical docs (_meta/, README, migrations, tests) are out of scope. The live serving endpoint
functions/api/frames.js and venue-frames.js / frames-v.js are legitimate and must remain."""
import re, shutil, subprocess, sys
from pathlib import Path

fails = []
root = Path.cwd()
SCAN = [root / d for d in ('functions', 'public', 'src') if (root / d).is_dir()]
EXT = {'.js', '.mjs', '.ts', '.astro', '.html', '.css'}

# Retired engine must really be gone for this task to be meaningful.
for gone in ('public/assets/frames.js', 'functions/api/admin/frames.js', 'public/church/index.html'):
    if (root / gone).exists():
        fails.append('%s exists again (retired church engine file)' % gone)

DEAD = [
    (re.compile(r'(?<![\w/.-])frames\.js\b'), 'bare reference to retired frames.js engine'),
    (re.compile(r'admin/frames\.js'), 'reference to retired functions/api/admin/frames.js'),
    (re.compile(r'assets/frames\.js'), 'reference to retired public/assets/frames.js'),
]
files = []
for base in SCAN:
    for p in base.rglob('*'):
        if p.is_file() and p.suffix in EXT and 'vendor' not in p.parts and 'node_modules' not in p.parts:
            files.append(p)
for p in files:
    lines = p.read_text(errors='replace').splitlines()
    for n, line in enumerate(lines, 1):
        for rx, why in DEAD:
            if rx.search(line):
                fails.append('%s:%d %s: %s' % (p.relative_to(root), n, why, line.strip()[:100]))
    # paragraph level: consecutive comment lines that tie church/legacy to the retired customFrames/admin-frames flow
    para = []
    for n, line in enumerate(lines + [''], 1):
        s = line.strip()
        if s.startswith(('//', '*', '/*')):
            para.append((n, s))
            continue
        if para:
            text = ' '.join(t for _, t in para)
            if not re.search(r'retired|removed|deleted|no longer|gone', text, re.I) and re.search(r'church', text, re.I) and re.search(r'legacy|separate', text, re.I) and \
               re.search(r'customFrames\s+flow|/api/admin/frames(?![-\w])|frames\.js\b(?<!venue-frames\.js)', text):
                fails.append('%s:%d comment still describes a separate legacy church frames flow' % (p.relative_to(root), para[0][0]))
            para = []

# live code must still parse
node = shutil.which('node')
if node:
    for rel in ('functions/api/admin/venue-frames.js', 'functions/api/settings.js', 'public/admin-page/admin.js'):
        f = root / rel
        if f.is_file():
            r = subprocess.run([node, '--check', str(f)], capture_output=True, text=True, timeout=30, cwd=str(root))
            if r.returncode:
                fails.append('%s no longer parses: %s' % (rel, r.stderr.strip()[:150]))
        else:
            fails.append('%s missing' % rel)
for keep in ('functions/api/frames.js', 'functions/api/admin/venue-frames.js'):
    if not (root / keep).is_file():
        fails.append('live file removed: ' + keep)
if fails:
    print('FAIL'); [print(' -', x) for x in fails[:15]]; sys.exit(1)
print('PASS')
