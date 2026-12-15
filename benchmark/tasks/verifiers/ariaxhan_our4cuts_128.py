"""Oracle: retired venue slug worldcup 301s to soccer in /v booth and board routes (behavioral, offline)."""
import json, os, shutil, subprocess, sys, tempfile

fails = []
if not shutil.which('node'):
    print('node is required for this oracle'); sys.exit(2)
src = os.path.join(os.getcwd(), 'functions')
if not os.path.isdir(src):
    print('functions/ missing'); sys.exit(1)
JS = r'''
const out = [];
const run = async (file, path, slug) => {
  const m = await import(file);
  const env = {};
  const r = await m.onRequestGet({ params: { slug }, env, request: new Request('https://example.test' + path) });
  return { status: r.status, location: r.headers.get('location') };
};
const cases = [
  ['booth', process.argv[2] + '/v/[slug]/index.js', '/v/worldcup/', 'worldcup'],
  ['booth-noslash', process.argv[2] + '/v/[slug]/index.js', '/v/worldcup', 'worldcup'],
  ['board', process.argv[2] + '/v/[slug]/board.js', '/v/worldcup/board', 'worldcup'],
  ['board-qs', process.argv[2] + '/v/[slug]/board.js', '/v/worldcup/board?x=1', 'worldcup'],
  ['booth-live', process.argv[2] + '/v/[slug]/index.js', '/v/soccer/', 'soccer'],
  ['board-live', process.argv[2] + '/v/[slug]/board.js', '/v/soccer/board', 'soccer'],
];
for (const [name, file, path, slug] of cases) {
  try { out.push({ name, ...(await run(file, path, slug)) }); }
  catch (e) { out.push({ name, error: String(e && e.message || e) }); }
}
console.log(JSON.stringify(out));
'''
with tempfile.TemporaryDirectory() as d:
    dst = os.path.join(d, 'functions')
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns('node_modules'))
    open(os.path.join(d, 'package.json'), 'w').write('{"type":"module"}')
    open(os.path.join(d, 'run.mjs'), 'w').write(JS)
    p = subprocess.run(['node', os.path.join(d, 'run.mjs'), dst], capture_output=True, text=True, timeout=40, cwd=d)
    if p.returncode != 0:
        print('node failed:', p.stderr[-400:]); sys.exit(1)
    res = {r['name']: r for r in json.loads(p.stdout.strip().splitlines()[-1])}

def loc_path(r):
    from urllib.parse import urlparse
    return urlparse(r.get('location') or '')

for name, want in (('booth', '/v/soccer/'), ('booth-noslash', '/v/soccer'), ('board', '/v/soccer/board'), ('board-qs', '/v/soccer/board')):
    r = res[name]
    if r.get('status') != 301:
        fails.append('%s: expected 301, got %r' % (name, r)); continue
    u = loc_path(r)
    if u.path != want:
        fails.append('%s: redirect path %r, expected %r' % (name, u.path, want))
    if name == 'board-qs' and 'x=1' not in u.query:
        fails.append('board-qs: query string dropped')
for name in ('booth-live', 'board-live'):
    if res[name].get('status') == 301:
        fails.append('%s: current slug must not redirect' % name)
if fails:
    print('\n'.join(fails)); sys.exit(1)
print('PASS')
