#!/usr/bin/env python3
"""Oracle for our4cuts#57: per-shot countdown (5s for shot 1, 3s for shots 2-4) in public/v/assets/booth-v.js.

A node harness (no network, no browser) evaluates the CONFIG literal and executes the real capture-loop
countdown code from the file against Proxy stubs, recording the number each shot's countdown starts at
and the total sleep time. Checks:
  - CONFIG.shotCountdowns is the array [5, 3, 3, 3] and CONFIG.countdownSeconds is still defined
  - the capture loop starts shots at 5, 3, 3, 3 seconds
  - with a short array the missing shots fall back to CONFIG.countdownSeconds
"""
import json, os, shutil, subprocess, sys, tempfile

TARGET = 'public/v/assets/booth-v.js'
fails = []
node = shutil.which('node')
if not node:
    print('FAIL: node not available'); sys.exit(1)
if not os.path.isfile(TARGET):
    print('FAIL: missing ' + TARGET); sys.exit(1)

HARNESS = r"""
import { readFileSync } from 'node:fs';
const src = readFileSync(process.argv[2], 'utf8');
function match(s, open) {  // index just after the brace that matches s[open]
  let depth = 0, q = null;
  for (let k = open; k < s.length; k++) {
    const c = s[k];
    if (q) { if (c === '\\') k++; else if (c === q) q = null; continue; }
    if (c === '"' || c === "'" || c === '`') { q = c; continue; }
    if (c === '/' && s[k + 1] === '/') { while (k < s.length && s[k] !== '\n') k++; continue; }
    if (c === '/' && s[k + 1] === '*') { k = s.indexOf('*/', k + 2) + 1; continue; }
    if (c === '{') depth++;
    else if (c === '}') { depth--; if (depth === 0) return k + 1; }
  }
  return -1;
}
const out = {};
let cfgText = null;
{
  const m = /(?:const|let|var)\s+CONFIG\s*=\s*\{/.exec(src);
  if (m) { const o = m.index + m[0].length - 1; cfgText = src.slice(o, match(src, o)); }
}
if (!cfgText) { out.error = 'CONFIG literal not found'; console.log('@@RESULT@@' + JSON.stringify(out)); process.exit(0); }
const mkConfig = () => new Function('return (' + cfgText + ')')();
let CONFIG0;
try { CONFIG0 = mkConfig(); } catch (e) { out.error = 'CONFIG not evaluable: ' + e; console.log('@@RESULT@@' + JSON.stringify(out)); process.exit(0); }
out.config = { shotCountdowns: CONFIG0.shotCountdowns ?? null, countdownSeconds: CONFIG0.countdownSeconds ?? null, shotCount: CONFIG0.shotCount };

// locate the capture loop that contains the countdown
let body = null, header = null;
const re = /for\s*\(\s*(?:let|var)\s+(\w+)\s*=\s*0\s*;\s*\1\s*<\s*CONFIG\.shotCount\s*;[^)]*\)\s*\{/g;
let m;
while ((m = re.exec(src))) {
  const open = m.index + m[0].length - 1, end = match(src, open);
  const b = src.slice(open + 1, end - 1);
  if (/countdown/i.test(b)) { body = b; header = m[0]; break; }
}
if (body === null) { out.error = 'capture loop over CONFIG.shotCount with a countdown not found'; console.log('@@RESULT@@' + JSON.stringify(out)); process.exit(0); }
// truncate after the inner 1-second countdown loop when present
const inner = /for\s*\(\s*(?:let|var)\s+(\w+)\s*=\s*[^;]+;\s*\1\s*>\s*0\s*;\s*\1--\s*\)\s*\{/.exec(body);
if (inner) { const o = inner.index + inner[0].length - 1; body = body.slice(0, match(body, o)); }

function runWith(CONFIG) {
  let starts = [], sleeps = [], cur = null, err = null;
  const mk = () => {
    const target = function () {};
    return new Proxy(target, {
      get(_t, k) {
        if (k === 'then' || k === Symbol.iterator || k === Symbol.asyncIterator) return undefined;
        if (k === Symbol.toPrimitive) return () => 'x';
        if (k === 'length') return 0;
        return mk();
      },
      set(_t, k, v) {
        if (k === 'textContent' && cur && /^\d+$/.test(String(v)) && Number(v) > 0) cur.push(Number(v));
        return true;
      },
      apply() { return mk(); },
      construct() { return mk(); },
    });
  };
  const g = new Proxy({}, {
    has(_t, k) { return k !== '__body'; },
    get(_t, k) {
      if (k === Symbol.unscopables) return undefined;
      if (k === 'CONFIG') return CONFIG;
      if (k === 'sleep' || k === 'delay' || k === 'wait') return async (ms) => { if (cur) cur.sleep = (cur.sleep || 0) + Number(ms); };
      if (k === 'setTimeout') return (f, ms) => { if (cur) cur.sleep = (cur.sleep || 0) + Number(ms); Promise.resolve().then(f); return 0; };
      if (typeof k === 'string' && k in globalThis && !['window', 'document', 'navigator', 'self', 'top'].includes(k)) return globalThis[k];
      return mk();
    },
    set() { return true; },
  });
  const code = `with (__g) { return (async () => { ${header.replace(/\)\s*\{$/, ') {')}
      __begin(); try { ${body} } catch (e) { __err(e); } __end(); } })(); }`;
  const results = [];
  const api = { __begin() { cur = []; }, __end() { results.push(cur); cur = null; }, __err(e) { err = String(e); } };
  const gg = new Proxy(g, { has: (t, k) => k in api || Reflect.has(t, k), get: (t, k) => (k in api ? api[k] : t[k]) });
  return new Function('__g', code)(gg).then(() => ({ starts: results.map(r => r[0] ?? null), sleep: results.map(r => r.sleep ?? null), err }));
}
out.real = await runWith(mkConfig());
const C2 = mkConfig(); C2.shotCountdowns = [5]; C2.countdownSeconds = 7;
out.fallback = await runWith(C2);
console.log('@@RESULT@@' + JSON.stringify(out));
"""

d = tempfile.mkdtemp()
try:
    hp = os.path.join(d, 'harness.mjs')
    open(hp, 'w').write(HARNESS)
    r = subprocess.run([node, hp, os.path.abspath(TARGET)], cwd=d, capture_output=True, text=True, timeout=40)
finally:
    shutil.rmtree(d, ignore_errors=True)
if '@@RESULT@@' not in r.stdout:
    print('FAIL: harness crashed: ' + (r.stderr or r.stdout)[-600:]); sys.exit(1)
res = json.loads(r.stdout.split('@@RESULT@@', 1)[1])
if res.get('error'):
    print('FAIL: ' + res['error']); sys.exit(1)

c = res['config']
if c.get('shotCountdowns') != [5, 3, 3, 3]:
    fails.append('CONFIG.shotCountdowns must be [5, 3, 3, 3], got %r' % (c.get('shotCountdowns'),))
if not isinstance(c.get('countdownSeconds'), (int, float)):
    fails.append('CONFIG.countdownSeconds fallback must remain defined')
if c.get('shotCount') != 4:
    fails.append('CONFIG.shotCount must stay 4')
real = res['real']
if real['starts'] != [5, 3, 3, 3]:
    fails.append('capture loop countdown starts per shot %r, expected [5, 3, 3, 3] (error: %s)' % (real['starts'], real.get('err')))
elif any(s is not None and s != st * 1000 for s, st in zip(real['sleep'], real['starts'])):
    fails.append('countdown wait time does not match the displayed seconds: %r' % (real['sleep'],))
fb = res['fallback']
if fb['starts'] != [5, 7, 7, 7]:
    fails.append('shots without a shotCountdowns entry must fall back to CONFIG.countdownSeconds; got %r' % (fb['starts'],))

if fails:
    print('FAILURES:')
    for f in fails: print(' - ' + f)
    sys.exit(1)
print('PASS')
