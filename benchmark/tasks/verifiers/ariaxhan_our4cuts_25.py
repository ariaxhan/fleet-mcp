#!/usr/bin/env python3
"""Oracle for our4cuts#25: FRAME_SLOTS / MAX_PNG (and builtin id) constants have one source of truth (static + node load checks)."""
import re, subprocess, sys
from pathlib import Path

fails = []
roots = [Path(p) for p in ('functions', 'public', 'src') if Path(p).is_dir()]
files = [p for r in roots for p in r.rglob('*') if p.is_file() and p.suffix in ('.js', '.mjs', '.ts', '.astro') and 'node_modules' not in p.parts]
MAXRE = re.compile(r'10\s*\*\s*1024\s*\*\s*1024|10485760|10\s*\*\s*1048576')
SLOTRE = re.compile(r'x:\s*60,\s*y:\s*120,\s*w:\s*960,\s*h:\s*360')
canon = Path('functions/lib/frame-spec.js')
if not canon.is_file(): print('missing functions/lib/frame-spec.js'); sys.exit(1)

def strip_comments(t):
    t = re.sub(r'/\*.*?\*/', '', t, flags=re.S)
    return re.sub(r'(^|[^:\'"])//[^\n]*', r'\1', t)

geom_files, max_server, max_assign = [], [], []
for p in files:
    t = strip_comments(p.read_text(errors='replace'))
    if SLOTRE.search(t): geom_files.append(str(p))
    if MAXRE.search(t) and p.parts[0] == 'functions': max_server.append(str(p))
    if re.search(r'MAX_FRAME_BYTES\s*=\s*(10|[0-9_]{6,})', t) or (re.search(r'(const|let|var)\s+MAX_PNG\s*=\s*(10|[0-9_]{6,})', t) and str(p) != str(canon)):
        max_assign.append(str(p))
if len(geom_files) != 1: fails.append(f'FRAME_SLOTS geometry must be defined in exactly one source file, found in {geom_files}')
if len(max_server) != 1: fails.append(f'10 MB MAX_PNG limit must be defined once under functions/, found in {max_server}')
if max_assign: fails.append(f'hand-synced size literal still assigned in {max_assign}')
# the admin UI must not carry its own copy of per-layout slot literals (the 4 layouts)
admin = Path('public/admin-page/admin.js')
if admin.is_file():
    at = strip_comments(admin.read_text(errors='replace'))
    if len(re.findall(r'\{\s*x:\s*\d+\s*,\s*y:\s*\d+\s*,\s*w:\s*\d+\s*,\s*h:\s*\d+\s*\}', at)) > 0: fails.append('admin.js still hand-copies slot rectangles')
    if not re.search(r'FRAME_SLOTS', at): fails.append('admin.js no longer uses FRAME_SLOTS')
    r = subprocess.run(['node', '--check', str(admin)], capture_output=True, text=True)
    if r.returncode: fails.append('admin.js does not parse: ' + r.stderr[-200:])

# modules still load and the consumers share the canonical values
js = r"""
import { pathToFileURL } from 'node:url'; import path from 'node:path';
const u = f => pathToFileURL(path.resolve(f)).href;
const fs_ = await import(u('functions/lib/frame-spec.js'));
const png = await import(u('functions/lib/png.js'));
const L = [...fs_.FRAME_LAYOUTS];
const out = { layouts: L, w: png.FRAME_CANVAS_W, h: png.FRAME_CANVAS_H };
for (const l of L) { const s = fs_.specForLayout(l); out[l] = !!(s && s.layout === l && s.photoSlots && s.photoSlots.length === 4); }
const vf = await import(u('functions/api/admin/venue-frames.js'));
out.vf = typeof vf.onRequestPost;
console.log(JSON.stringify(out));
"""
r = subprocess.run(['node', '--no-warnings', '--input-type=module', '-e', js], capture_output=True, text=True, timeout=40)
if r.returncode: fails.append('frame modules fail to load: ' + r.stderr.strip()[-300:])
else:
    import json
    o = json.loads(r.stdout.strip().splitlines()[-1])
    if (o['w'], o['h']) != (1080, 1920): fails.append(f'frame canvas changed: {o["w"]}x{o["h"]}')
    if not o['layouts'] or any(not o[l] for l in o['layouts']): fails.append('specForLayout no longer returns specs for every layout')
    if o['vf'] != 'function': fails.append('venue-frames endpoint no longer exports onRequestPost')
if fails: print('FAIL'); print('\n'.join(fails)); sys.exit(1)
print('PASS')
