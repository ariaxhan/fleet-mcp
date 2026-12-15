"""Oracle: every admin API handler answers 401 for no session and 403 for a logged-in non-admin (offline, via node)."""
import json, os, shutil, subprocess, sys, tempfile

if not shutil.which('node'):
    print('node is required for this oracle'); sys.exit(2)
src = os.path.join(os.getcwd(), 'functions')
if not os.path.isdir(os.path.join(src, 'api', 'admin')):
    print('functions/api/admin missing'); sys.exit(1)
JS = r'''
import fs from 'node:fs';
import path from 'node:path';
const root = process.argv[2];
const dir = path.join(root, 'api', 'admin');
const METHODS = { onRequestGet: 'GET', onRequestPost: 'POST', onRequestPut: 'PUT', onRequestDelete: 'DELETE', onRequestPatch: 'PATCH' };
const out = [];
const call = async (fn, method, user) => {
  const env = { ADMIN_EMAILS: 'the-admin@example.com' };
  const request = new Request('https://example.test/api/admin/x?id=abcdefgh1&action=hide&venue=soccer', { method });
  const ctx = { request, env, params: {}, data: { user }, waitUntil() {}, next: async () => new Response('next') };
  const r = await fn(ctx);
  return r.status;
};
for (const f of fs.readdirSync(dir).filter(f => f.endsWith('.js') && f !== 'me.js').sort()) {
  const mod = await import(path.join(dir, f));
  for (const [exp, method] of Object.entries(METHODS)) {
    if (typeof mod[exp] !== 'function') continue;
    const rec = { file: f, method };
    try { rec.anon = await call(mod[exp], method, null); } catch (e) { rec.anon_err = String(e && e.message || e); }
    try { rec.nonadmin = await call(mod[exp], method, { email: 'someone-else@example.com', id: 'u1' }); } catch (e) { rec.nonadmin_err = String(e && e.message || e); }
    out.push(rec);
  }
}
console.log(JSON.stringify(out));
'''
with tempfile.TemporaryDirectory() as d:
    dst = os.path.join(d, 'functions')
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns('node_modules'))
    open(os.path.join(d, 'package.json'), 'w').write('{"type":"module"}')
    open(os.path.join(d, 'run.mjs'), 'w').write(JS)
    p = subprocess.run(['node', os.path.join(d, 'run.mjs'), dst], capture_output=True, text=True, timeout=45, cwd=d)
    if p.returncode != 0:
        print('node failed:', p.stderr[-400:]); sys.exit(1)
    recs = json.loads(p.stdout.strip().splitlines()[-1])
fails = []
if len(recs) < 10:
    fails.append('too few admin handlers discovered: %d' % len(recs))
for r in recs:
    tag = '%s %s' % (r['file'], r['method'])
    if r.get('anon') != 401:
        fails.append('%s: no session expected 401, got %r' % (tag, r.get('anon', r.get('anon_err'))))
    if r.get('nonadmin') != 403:
        fails.append('%s: logged-in non-admin expected 403, got %r' % (tag, r.get('nonadmin', r.get('nonadmin_err'))))
if fails:
    print('\n'.join(fails)); sys.exit(1)
print('PASS')
