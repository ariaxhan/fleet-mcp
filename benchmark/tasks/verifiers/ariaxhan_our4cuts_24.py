#!/usr/bin/env python3
"""Oracle for our4cuts#24 (AD-7): admin state-changing POSTs reject cross-origin requests. Offline, uses node."""
import json, re, shutil, subprocess, sys, tempfile
from pathlib import Path

if not shutil.which('node'):
    print('node unavailable'); sys.exit(2)

HARNESS = r'''
import { readdirSync, existsSync } from 'node:fs';
const root = process.argv[2];
const A = await import(root + '/functions/lib/auth.js');
let mw = null;
if (existsSync(root + '/functions/_middleware.js')) mw = (await import(root + '/functions/_middleware.js')).onRequest;
const mws = [].concat(mw || []);

function kv() { const m = new Map(); return { async get(k) { return m.has(k) ? m.get(k) : null; }, async put(k, v) { m.set(k, v); }, async delete(k) { m.delete(k); }, async list() { return { keys: [] }; } }; }
const env = { SESSIONS: kv(), USERS: kv(), ADMIN_EMAILS: 'boss@example.com' };
const user = { id: 'u1', email: 'boss@example.com' };
await A.putUser(env, user);
const token = await A.createSession(env, 'u1');
const cookie = '__Host-session=' + token;

async function call(handler, method, path, headers) {
  const request = new Request('https://our4cuts.com' + path, { method, headers: { cookie, ...headers }, body: method === 'DELETE' ? undefined : '{}' });
  const context = { request, env, data: {}, params: {}, waitUntil() {} };
  let i = 0;
  context.next = async () => { const f = mws[i++]; return f ? f(context) : handler(context); };
  try { const r = await context.next(); return r.status; } catch (e) { return 'threw:' + String(e.message).slice(0, 60); }
}

const out = { endpoints: [] };
const dir = root + '/functions/api/admin';
for (const f of readdirSync(dir).filter(f => f.endsWith('.js'))) {
  let mod; try { mod = await import(dir + '/' + f); } catch (e) { continue; }
  for (const [exp, method] of [['onRequestPost', 'POST'], ['onRequestPut', 'PUT'], ['onRequestDelete', 'DELETE']]) {
    if (typeof mod[exp] !== 'function') continue;
    const path = '/api/admin/' + f.replace('.js', '') + '?id=e2ecsrf01&action=hide&to=venue-b&venue=venue-a';
    const evil = await call(mod[exp], method, path, { origin: 'https://evil.example.com', 'content-type': 'application/json' });
    const evilRef = await call(mod[exp], method, path, { referer: 'https://evil.example.com/page', 'content-type': 'application/json' });
    const same = await call(mod[exp], method, path, { origin: 'https://our4cuts.com', 'content-type': 'application/json' });
    out.endpoints.push({ f, method, evil, evilRef, same });
  }
}
console.log('RESULT' + JSON.stringify(out));
'''

fails = []
with tempfile.TemporaryDirectory() as d:
    h = Path(d) / 'h.mjs'; h.write_text(HARNESS)
    p = subprocess.run(['node', str(h), str(Path.cwd().resolve())], capture_output=True, text=True, timeout=50, cwd=d)
m = re.search(r'RESULT(\{.*\})', p.stdout)
if not m:
    print('FAIL: harness produced no result: ' + (p.stderr or p.stdout)[-300:]); sys.exit(1)
o = json.loads(m.group(1))
BLOCK = (401, 403, 419)
if not o['endpoints']:
    fails.append('no admin mutation endpoints exercised')
for e in o['endpoints']:
    tag = '%s %s' % (e['method'], e['f'])
    if e['evil'] not in BLOCK:
        fails.append('%s: cross-origin Origin request not rejected (status %s)' % (tag, e['evil']))
    if e['evilRef'] not in BLOCK:
        fails.append('%s: cross-origin Referer request not rejected (status %s)' % (tag, e['evilRef']))
hide = [e for e in o['endpoints'] if e['f'] == 'hide.js']
if hide and hide[0]['same'] in (401, 403, 419):
    token_mech = any(re.search(r'csrf[-_ ]?token|x-csrf', f.read_text(errors='replace'), re.I)
                     for f in Path('functions').rglob('*.js'))
    if not token_mech:
        fails.append('same-origin admin request is rejected (status %s)' % hide[0]['same'])
if fails:
    print('FAIL'); [print(' -', x) for x in fails]; sys.exit(1)
print('PASS')
