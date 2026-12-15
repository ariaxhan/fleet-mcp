import json, os, subprocess, sys, tempfile
if not os.path.isfile('functions/api/stripe/webhook.js') or not os.path.isdir('migrations'):
    print('repo layout missing'); sys.exit(1)
HARNESS = r'''
import { DatabaseSync } from 'node:sqlite';
import { readFileSync, readdirSync } from 'node:fs';
import { createHmac } from 'node:crypto';
import { pathToFileURL } from 'node:url';
const root = process.argv[2];
const { onRequestPost } = await import(pathToFileURL(root + '/functions/api/stripe/webhook.js').href);
const sqlite = new DatabaseSync(':memory:');
for (const f of readdirSync(root + '/migrations').filter(f => f.endsWith('.sql')).sort()) sqlite.exec(readFileSync(root + '/migrations/' + f, 'utf8'));
const db = { prepare(sql) { const s = sqlite.prepare(sql); let a = [];
  return { bind(...v) { a = v; return this; }, async all() { return { results: s.all(...a) }; },
    async first() { return s.get(...a) || null; }, async run() { return { success: true, meta: { changes: s.run(...a).changes } }; } }; } };
const fetches = [];
globalThis.fetch = async (url, opts) => { fetches.push(String((opts && opts.body) || '')); return new Response(JSON.stringify({ id: 'em_1' }), { status: 200 }); };
const quiet = () => {}; console.log = quiet; console.error = quiet; console.warn = quiet; console.info = quiet;
const env = { STRIPE_SECRET_KEY: 'sk_test_local', STRIPE_WEBHOOK_SECRET: 'whsec_local', DB: db,
  RESEND_API_KEY: 're_test', ALERT_EMAIL: 'team@example.invalid', ADMIN_EMAILS: 'team@example.invalid', INQUIRY_EMAIL: 'team@example.invalid' };
async function send(eventId, session) {
  const raw = JSON.stringify({ id: eventId, type: 'checkout.session.completed', data: { object: session } });
  const t = Math.floor(Date.now() / 1000);
  const sig = createHmac('sha256', env.STRIPE_WEBHOOK_SECRET).update(`${t}.${raw}`).digest('hex');
  const r = await onRequestPost({ env, request: new Request('https://example.test/api/stripe/webhook',
    { method: 'POST', headers: { 'Stripe-Signature': `t=${t},v1=${sig}` }, body: raw }) });
  return r.status;
}
const tables = () => sqlite.prepare("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").all().map(r => r.name);
function dump(skip = []) { const o = {}; for (const t of tables()) if (!skip.includes(t)) o[t] = sqlite.prepare(`SELECT * FROM "${t}"`).all(); return o; }
const has = (obj, needle) => JSON.stringify(obj).includes(needle);
const out = {};
// A: paid session without recognised metadata
out.statusA = await send('evt_A', { id: 'cs_UNKNOWN_A', payment_status: 'paid', mode: 'payment', metadata: {} });
const fetchA = fetches.join('\n');
out.recordedA = has(dump(['stripe_processed_events']), 'cs_UNKNOWN_A') || fetchA.includes('cs_UNKNOWN_A');
// control venue with complete billing link
out.statusC = await send('evt_C', { id: 'cs_CONTROL_C', payment_status: 'paid', mode: 'subscription', customer: 'cus_ok', subscription: 'sub_ok',
  customer_details: { email: 'buyer@example.invalid' }, metadata: { purchase_type: 'venue', slug: 'ctrl-venue', venue_name: 'Ctrl', plan: 'standard' } });
// B: venue provisioned with no Stripe customer
out.statusB = await send('evt_B', { id: 'cs_NULLCUST_B', payment_status: 'paid', mode: 'subscription', customer: null, subscription: null,
  customer_details: { email: 'buyer2@example.invalid' }, metadata: { purchase_type: 'venue', slug: 'orphan-venue', venue_name: 'Orphan', plan: 'standard' } });
const d = dump(['stripe_processed_events']);
const alertB = fetches.some(b => b.includes('cs_NULLCUST_B') || b.includes('orphan-venue') && /recover|manual|billing|customer/i.test(b));
const vrows = Object.fromEntries(sqlite.prepare('SELECT * FROM venues').all().map(r => [r.slug, r]));
const BASE = new Set(['venue_id','slug','name','salt_secret_name','stripe_customer_id','stripe_subscription_id','plan','subscription_status','created_at']);
let flagDiff = false;
if (vrows['orphan-venue'] && vrows['ctrl-venue']) for (const k of Object.keys(vrows['orphan-venue'])) {
  if (!BASE.has(k) && JSON.stringify(vrows['orphan-venue'][k]) !== JSON.stringify(vrows['ctrl-venue'][k])) flagDiff = true;
}
out.venueCreated = !!vrows['orphan-venue'];
out.recordedB = has(d, 'cs_NULLCUST_B') || alertB || flagDiff;
out.controlFlagged = has(d, 'cs_CONTROL_C');
console.log = process.stdout.write.bind(process.stdout) && ((s) => process.stdout.write(s + '\n'));
console.log(JSON.stringify(out));
'''
fails = []
with tempfile.TemporaryDirectory() as t:
    h = os.path.join(t, 'h.mjs'); open(h, 'w').write(HARNESS)
    try:
        r = subprocess.run(['node', '--no-warnings', h, os.getcwd()], capture_output=True, text=True, timeout=50)
    except (OSError, subprocess.TimeoutExpired) as e:
        print('could not run node harness: %s' % e); sys.exit(1)
line = [l for l in r.stdout.splitlines() if l.startswith('{')]
if not line:
    print('harness failed: ' + (r.stderr or r.stdout)[-500:]); sys.exit(1)
o = json.loads(line[-1])
if not o['recordedA']:
    fails.append('paid checkout session with unrecognised metadata leaves no durable recovery record or alert (only acked)')
if o['statusA'] not in (200, 500):
    fails.append('unexpected webhook status for unrecognised paid session: %s' % o['statusA'])
if not o['venueCreated']:
    fails.append('venue purchase no longer provisions a venue row')
if not o['recordedB']:
    fails.append('venue provisioned with NULL stripe customer leaves no recovery flag or alert')
if o['controlFlagged']:
    fails.append('a fully linked venue purchase was flagged for manual recovery (false positive)')
if o['statusC'] != 200:
    fails.append('fully linked venue purchase no longer acknowledged with 200 (%s)' % o['statusC'])
if fails:
    print('\n'.join(fails)); sys.exit(1)
print('PASS')
