import glob, json, os, re, sqlite3, subprocess, sys, tempfile
fails = []
mig = sorted(glob.glob('migrations/*.sql'))
if not mig or not os.path.isfile('functions/api/cron/sweep.js'):
    print('repo layout missing'); sys.exit(1)

def schema_cols(files):
    c = sqlite3.connect(':memory:')
    for f in files:
        try:
            c.executescript(open(f, encoding='utf-8').read())
        except sqlite3.Error as e:
            fails.append('migration %s failed to apply: %s' % (f, e))
    return c

c = schema_cols(mig)
cols = [r[1] for r in c.execute('PRAGMA table_info(events)')]
marker = [x for x in cols if re.search(r'perm|exempt|protect|keep|pinned|always|never_?expire|is_test|test_event', x, re.I)]
if not marker:
    fails.append('no durable permanent/test marker column on events after applying migrations')
else:
    m = marker[0]
    info = {r[1]: r for r in c.execute('PRAGMA table_info(events)')}
    # (1) Behavioural: full sweep run leaves marked events unchanged, unmarked expired events still processed.
    harness = r'''
import { DatabaseSync } from 'node:sqlite';
import { readFileSync, readdirSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
const root = process.argv[2], M = process.argv[3];
const { onRequestPost } = await import(pathToFileURL(root + '/functions/api/cron/sweep.js').href);
const sqlite = new DatabaseSync(':memory:');
for (const f of readdirSync(root + '/migrations').filter(f => f.endsWith('.sql')).sort()) sqlite.exec(readFileSync(root + '/migrations/' + f, 'utf8'));
const warnAt = sqlite.prepare("SELECT datetime('now', '+330 minutes') AS t").get().t;
const rows = [['p-active','active','2000-01-01',null,1],['p-expired','expired','2000-01-01',null,1],
  ['p-final','expired','2000-01-01','2000-01-03',1],['p-warn','active',warnAt,null,1],['p-old-active','active','2000-01-01','2000-01-03',1],
  ['n-active','active','2000-01-01',null,0]];
for (const [id,status,exp,purge,perm] of rows) {
  sqlite.prepare(`INSERT INTO events (event_id, slug, name, status, expires_at, purge_at, ${M}, started_at) VALUES (?,?,?,?,?,?,?,'1999-01-01')`)
    .run(id,id,id,status,exp,purge,perm);
}
const snap = () => sqlite.prepare("SELECT * FROM events WHERE event_id LIKE 'p-%' ORDER BY event_id").all();
const before = snap();
const db = { prepare(sql) { const s = sqlite.prepare(sql); let a = [];
  return { bind(...v) { a = v; return this; }, async all() { return { results: s.all(...a) }; },
    async first() { return s.get(...a) || null; }, async run() { return { success: true, meta: { changes: s.run(...a).changes } }; } }; } };
const boom = new Proxy({}, { get() { return () => { throw new Error('permanent media touched'); }; } });
const out = {};
const req = () => new Request('https://example.test/api/cron/sweep', { method: 'POST', headers: { 'x-cron-secret': 's' } });
for (let i = 0; i < 3; i++) {
  const r = await (await onRequestPost({ request: req(), env: { DB: db, CRON_SECRET: 's', MEDIA: boom, ARCHIVE: boom } })).json();
  out.last = r;
}
out.unchanged = JSON.stringify(snap()) === JSON.stringify(before);
out.control = sqlite.prepare("SELECT status FROM events WHERE event_id='n-active'").get().status;
console.log(JSON.stringify(out));
'''
    with tempfile.TemporaryDirectory() as t:
        h = os.path.join(t, 'h.mjs'); open(h, 'w').write(harness)
        try:
            r = subprocess.run(['node', '--no-warnings', h, os.getcwd(), m], capture_output=True, text=True, timeout=50)
            line = [l for l in r.stdout.splitlines() if l.startswith('{')]
            if not line:
                fails.append('sweep harness failed: ' + (r.stderr or r.stdout)[-400:])
            else:
                o = json.loads(line[-1])
                if not o.get('unchanged'):
                    fails.append('a permanent event was modified by a full sweep run')
                for k in ('stageErrors', 'itemErrors'):
                    if o['last'].get(k):
                        fails.append('sweep reported %s=%s' % (k, o['last'][k]))
                if o.get('control') == 'active':
                    fails.append('non-permanent expired event no longer expires (sweep regressed)')
        except (OSError, subprocess.TimeoutExpired) as e:
            fails.append('could not run node harness: %s' % e)
    # (2) marker visible in admin event view
    cl = open('functions/api/admin/clients.js', encoding='utf-8').read() if os.path.isfile('functions/api/admin/clients.js') else ''
    if m not in cl:
        fails.append('admin clients API does not expose marker column ' + m)
    ui = ''.join(open(p, encoding='utf-8', errors='ignore').read() for p in glob.glob('public/admin-page/*.js'))
    if m not in ui and not re.search(r'permanent', ui, re.I):
        fails.append('admin UI does not render the permanent marker')
    elif m in ui and not re.search(r'textContent|innerText|innerHTML|classList|hidden', ui):
        fails.append('admin UI references marker but renders nothing')
# (3) regression test exists in tests/
tests = ''.join(open(p, encoding='utf-8', errors='ignore').read() for p in glob.glob('tests/*.test.mjs'))
if not (re.search(r'perman', tests, re.I) and 'onRequestPost' in tests):
    fails.append('no regression test covering a permanent event across a full sweep run')
if fails:
    print('\n'.join(fails)); sys.exit(1)
print('PASS')
