#!/usr/bin/env python3
"""Oracle for our4cuts#257: tests/layout.spec.js forceScreen() must mirror booth-v.js show():
besides moving .active it must toggle body.ambient-active (set only for the ambient screen, cleared
otherwise). Behavioural: extracts the in-page callback and runs it under node against a fake DOM."""
import json, re, shutil, subprocess, sys
from pathlib import Path

node = shutil.which('node')
p = Path('tests/layout.spec.js')
if not node or not p.is_file():
    print('FAIL: node or tests/layout.spec.js missing'); sys.exit(1)
src = p.read_text()
m = re.search(r'async function forceScreen\s*\(\s*page\s*,\s*screenId\s*\)\s*\{', src)
if not m:
    print('FAIL: forceScreen not found'); sys.exit(1)
i = m.end(); depth = 1
while depth and i < len(src):
    depth += {'{': 1, '}': -1}.get(src[i], 0); i += 1
body = src[m.end():i - 1]
body = re.sub(r'/\*.*?\*/|//[^\n]*', '', body, flags=re.S)
harness = r"""
const body = JSON.parse(process.argv[1]);
const mk = (init) => { const s = new Set(init); return { s, classList: {
  add: (c) => s.add(c), remove: (c) => s.delete(c), contains: (c) => s.has(c),
  toggle: (c, f) => { const on = f === undefined ? !s.has(c) : !!f; on ? s.add(c) : s.delete(c); return on; } } }; };
const run = async (id, bodyInit) => {
  const screens = ['screen-landing', 'screen-ambient', 'screen-uploading'].map((n) => ({ id: n, ...mk(n === 'screen-ambient' ? ['active'] : []) }));
  const b = mk(bodyInit);
  const document = { body: b, querySelectorAll: () => screens, getElementById: (x) => screens.find((s) => s.id === x) || null };
  const page = { evaluate: async (fn, arg) => { globalThis.document = document; return fn(arg); } };
  const forceScreen = new Function('page', 'screenId', 'return (async () => {' + body + '})()');
  await forceScreen(page, id);
  return { active: screens.filter((s) => s.s.has('active')).map((s) => s.id), amb: b.s.has('ambient-active') };
};
(async () => {
  const out = {};
  out.landing = await run('screen-landing', ['ambient-active']);
  out.ambient = await run('screen-ambient', []);
  out.uploading = await run('screen-uploading', ['ambient-active']);
  console.log(JSON.stringify(out));
})();
"""
r = subprocess.run([node, '-e', harness, json.dumps(body)], capture_output=True, text=True, timeout=30)
if r.returncode != 0:
    print('FAIL: harness error', r.stderr[-400:]); sys.exit(1)
o = json.loads(r.stdout.strip().splitlines()[-1])
fails = []
for k, sid in (('landing', 'screen-landing'), ('uploading', 'screen-uploading')):
    if o[k]['active'] != [sid]:
        fails.append('%s: active screens %s' % (k, o[k]['active']))
    if o[k]['amb']:
        fails.append('%s: body.ambient-active left set after forceScreen' % k)
if o['ambient']['active'] != ['screen-ambient']:
    fails.append('ambient: active screens %s' % o['ambient']['active'])
if not o['ambient']['amb']:
    fails.append('ambient: body.ambient-active not set for the ambient screen')
if fails:
    print('FAIL'); [print(' -', x) for x in fails]; sys.exit(1)
print('PASS')
