#!/usr/bin/env python3
"""Oracle for our4cuts#175 (payments hygiene grab-bag).

Behavioural, offline (a node harness with a mocked fetch and a mocked D1 binding; no network):
 1. SVG: user brand-asset allowlist (ORDER_MEDIA_RE in functions/api/stripe/checkout.js) must not admit
    .svg, unless the /media route forces a safe disposition (Content-Disposition or CSP sandbox).
 2. PII: when Resend answers 4xx with a body echoing the recipient, sendEmail must neither log nor
    return the raw address (it must still return an error object carrying the HTTP status).
 3. Dead letter: a paid event purchase whose customer email permanently bounces must leave a durable
    'undeliverable' record (a database write), not just an error log; no raw address in any log line.
Requires `node` (>=18) on PATH.
"""
import glob, json, os, re, shutil, subprocess, sys, tempfile

TREE = os.getcwd()
fails = []
node = shutil.which('node')
if not node:
    print('FAIL: node not available'); sys.exit(1)

HARNESS = r"""
import { createHmac } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
import { join } from 'node:path';
const tree = process.argv[2];
const mod = (p) => import(pathToFileURL(join(tree, p)).href);
const out = {};
const realFetch = globalThis.fetch;
const logs = [];
for (const k of ['log', 'info', 'warn', 'error', 'debug']) {
  const orig = console[k];
  console[k] = (...a) => { logs.push(a.map(x => typeof x === 'string' ? x : JSON.stringify(x)).join(' ')); };
}
// ---- 1. svg allowlist ----
try {
  const src = readFileSync(join(tree, 'functions/api/stripe/checkout.js'), 'utf8');
  const m = src.match(/ORDER_MEDIA_RE\s*=\s*(\/(?:\\.|\[(?:\\.|[^\]\n])*\]|[^\/\n\[])+\/[a-z]*)/);
  if (m) {
    const lit = m[1]; const i = lit.lastIndexOf('/');
    const re = new RegExp(lit.slice(1, i), lit.slice(i + 1));
    const h = 'a1b2c3d4e5f60718'.repeat(2);
    out.svg = { found: true, allowsSvg: ['logo', 'cover'].some(k => re.test(`/media/orders/${h}-${k}.svg`)),
                allowsPng: re.test(`/media/orders/${h}-logo.png`) };
  } else out.svg = { found: false };
} catch (e) { out.svg = { error: String(e) }; }
// ---- 2. sendEmail redaction ----
const ADDR = 'victim.person@example.com';
out.email = [];
try {
  const { sendEmail } = await mod('functions/lib/email.js');
  const bodies = [
    ['text', () => new Response(`Invalid \`to\` field: ${ADDR} is not a valid address`, { status: 422 })],
    ['json', () => Response.json({ name: 'validation_error', message: `The ${ADDR} address is suppressed`, statusCode: 422 }, { status: 422 })],
    ['json-array', () => Response.json({ name: 'validation_error', message: `Invalid recipients ["${ADDR}"]` }, { status: 422 })],
  ];
  for (const [label, mk] of bodies) {
    logs.length = 0;
    globalThis.fetch = async () => mk();
    let res, err = null;
    try { res = await sendEmail({ RESEND_API_KEY: 're_test', EMAIL_FROM: 'a@b.co' }, { to: ADDR, subject: 's', html: '<p>x</p>' }); }
    catch (e) { err = String(e); }
    out.email.push({ label, err, res, logLeak: logs.some(l => l.includes(ADDR)), retLeak: JSON.stringify(res || {}).includes(ADDR) });
  }
} catch (e) { out.email = { error: String(e) }; }
// ---- 3. permanent bounce on a paid event purchase ----
try {
  const { onRequestPost } = await mod('functions/api/stripe/webhook.js');
  const BOUNCE = 'bouncer.guest@example.com';
  const writes = [];
  logs.length = 0;
  globalThis.fetch = async () => Response.json({ name: 'validation_error', message: `Invalid to: ${BOUNCE}`, statusCode: 422 }, { status: 422 });
  const env = {
    STRIPE_SECRET_KEY: 'sk_test_local', STRIPE_WEBHOOK_SECRET: 'whsec_local', RESEND_API_KEY: 're_test',
    DB: { prepare(sql) { return {
      bind(...args) { this.args = args; return this; },
      async first() {
        if (/FROM events/i.test(sql)) return { customer_email: BOUNCE, link_emailed_at: null };
        return null;
      },
      async all() { return { results: [] }; },
      async run() { writes.push({ sql, args: this.args || [] }); return { success: true, meta: { changes: 1 } }; },
    }; } },
  };
  const event = { id: 'evt_bounce_1', type: 'checkout.session.completed', data: { object: {
    id: 'cs_bounce_1', mode: 'payment', payment_status: 'paid', customer_details: { email: BOUNCE },
    metadata: { purchase_type: 'event', slug: 'prom-night', event_name: 'Prom Night', plan: 'starter' },
  } } };
  const raw = JSON.stringify(event);
  const t = Math.floor(Date.now() / 1000);
  const sig = createHmac('sha256', env.STRIPE_WEBHOOK_SECRET).update(`${t}.${raw}`).digest('hex');
  const resp = await onRequestPost({ env, request: new Request('https://our4cuts.com/api/stripe/webhook', {
    method: 'POST', headers: { 'Stripe-Signature': `t=${t},v1=${sig}` }, body: raw }) });
  out.hook = { status: resp.status, writes, logLeak: logs.some(l => l.includes(BOUNCE)) };
} catch (e) { out.hook = { error: String(e && e.stack || e) }; }
globalThis.fetch = realFetch;
process.stdout.write('\n@@RESULT@@' + JSON.stringify(out));
"""

d = tempfile.mkdtemp()
try:
    hp = os.path.join(d, 'harness.mjs')
    open(hp, 'w').write(HARNESS)
    try:
        r = subprocess.run([node, hp, TREE], cwd=d, capture_output=True, text=True, timeout=45)
    except subprocess.TimeoutExpired:
        print('FAIL: harness timeout'); sys.exit(1)
finally:
    shutil.rmtree(d, ignore_errors=True)
if '@@RESULT@@' not in r.stdout:
    print('FAIL: harness crashed: ' + (r.stderr or r.stdout)[-500:]); sys.exit(1)
res = json.loads(r.stdout.split('@@RESULT@@', 1)[1])

# 1. svg
s = res.get('svg', {})
if s.get('error'):
    fails.append('svg check error: ' + s['error'])
elif s.get('found') and s.get('allowsSvg'):
    safe = False
    for p in glob.glob('functions/media/**/*.js', recursive=True) + glob.glob('functions/media.js'):
        t = open(p, encoding='utf-8', errors='replace').read()
        if re.search(r'content-disposition', t, re.I) or re.search(r'sandbox', t, re.I):
            safe = True
    if not safe:
        fails.append('order media allowlist admits .svg and /media forces no safe disposition/CSP sandbox')
elif s.get('found') and not s.get('allowsPng'):
    fails.append('order media allowlist no longer admits png brand assets')

# 2. redaction
e = res.get('email')
if isinstance(e, dict):
    fails.append('sendEmail harness error: ' + e.get('error', '?'))
else:
    for c in e:
        if c.get('err'):
            fails.append('sendEmail threw (%s): %s' % (c['label'], c['err']))
            continue
        if c['logLeak']: fails.append('sendEmail logs the raw recipient address on Resend 4xx (%s body)' % c['label'])
        if c['retLeak']: fails.append('sendEmail returns the raw recipient address in its error (%s body)' % c['label'])
        rr = c.get('res') or {}
        if not rr.get('error') or rr.get('status') != 422:
            fails.append('sendEmail must still return an error object with the HTTP status (%s body): %r' % (c['label'], rr))

# 3. dead letter
h = res.get('hook', {})
if h.get('error'):
    fails.append('webhook harness error: ' + h['error'][:300])
else:
    if h.get('logLeak'):
        fails.append('webhook logs the raw bouncing customer address')
    durable = []
    for w in h.get('writes', []):
        blob = w['sql'] + ' ' + ' '.join(str(a) for a in w['args'])
        if re.match(r'\s*(INSERT|UPDATE|REPLACE)', w['sql'], re.I) and re.search(r'undeliver|bounce|dead.?letter', blob, re.I):
            durable.append(w)
    if not durable:
        fails.append('permanent email bounce leaves no durable undeliverable record (status %s)' % h.get('status'))
    cols = set()
    for w in durable:
        cols.update(re.findall(r'\b\w*(?:undeliver|bounce|dead_?letter)\w*\b', w['sql'], re.I))
    mig = ''.join(open(p, encoding='utf-8', errors='replace').read() for p in glob.glob('migrations/*.sql'))
    for c in sorted(cols):
        if c.lower() in ('undeliverable',):
            continue
        if c not in mig and c.lower() not in ('payment_recovery',):
            fails.append('column/table %s is written but no migration defines it' % c)

if fails:
    print('FAILURES:')
    for f in fails: print(' - ' + f)
    sys.exit(1)
print('PASS')
