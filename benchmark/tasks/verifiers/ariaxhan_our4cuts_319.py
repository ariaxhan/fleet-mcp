#!/usr/bin/env python3
"""Oracle for our4cuts#319: venue checkout notes passthrough + team fulfillment email. Offline, uses node."""
import json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path

fails = []
def bad(m): fails.append(m)

HARNESS = r'''
import { createHmac } from 'node:crypto';
const root = process.argv[2];
const { onRequestPost: checkout } = await import(root + '/functions/api/stripe/checkout.js');
const { onRequestPost: webhook } = await import(root + '/functions/api/stripe/webhook.js');
const out = { errors: [] };
const ADDR = 'Zed Quux, 4821 Maple Lane, Springfield OR 97477';
const notes = 'Venue type: cafe\nShipping address: ' + ADDR + '\nPhone: 555-0100';
const writes = [], emails = [];
let metadata = {};
const env = {
  STRIPE_SECRET_KEY: 'sk_test_local', STRIPE_WEBHOOK_SECRET: 'whsec_local', RESEND_API_KEY: 're_test',
  ORDER_EMAIL: 'team@example.com', INQUIRY_EMAIL: 'team@example.com', ADMIN_EMAILS: 'team@example.com',
  DB: { prepare(sql) { return {
    bind(...args) { this.args = args; return this; },
    async first() { return null; }, async all() { return { results: [] }; },
    async run() { writes.push({ sql, args: this.args || [] }); return { meta: { changes: 1 }, success: true }; },
  }; }, async batch() { return []; } },
};
const orig = globalThis.fetch;
globalThis.fetch = async (url, opts) => {
  if (String(url).includes('api.stripe.com')) {
    const params = new URLSearchParams(opts.body);
    metadata = Object.fromEntries([...params].filter(([k]) => k.startsWith('metadata[')).map(([k, v]) => [k.slice(9, -1), v]));
    return Response.json({ id: 'cs_local', url: 'https://checkout.stripe.com/test' });
  }
  if (String(url).includes('resend.com')) { emails.push(JSON.parse(opts.body)); return Response.json({ id: 'e1' }); }
  return Response.json({});
};
try {
  const r = await checkout({ env, request: new Request('https://our4cuts.com/api/stripe/checkout', {
    method: 'POST', body: JSON.stringify({ type: 'venue', name: 'Harness Cafe', plan: 'standard', billing: 'monthly', kit: 'premium', notes }) }) });
  out.checkoutStatus = r.status;
  out.metadataHasAddress = Object.values(metadata).some(v => String(v).includes(ADDR));
  const event = { id: 'evt_h', type: 'checkout.session.completed', data: { object: {
    id: 'cs_h', mode: 'subscription', payment_status: 'paid', customer: 'cus_h', subscription: 'sub_h', metadata,
    customer_details: { email: 'buyer@example.org' } } } };
  const raw = JSON.stringify(event), t = Math.floor(Date.now() / 1000);
  const sig = createHmac('sha256', env.STRIPE_WEBHOOK_SECRET).update(t + '.' + raw).digest('hex');
  const w = await webhook({ env, request: new Request('https://our4cuts.com/api/stripe/webhook', {
    method: 'POST', headers: { 'Stripe-Signature': 't=' + t + ',v1=' + sig }, body: raw }) });
  out.webhookStatus = w.status;
  out.rowHasAddress = writes.some(x => /venues/i.test(x.sql) && /insert|update/i.test(x.sql) && x.args.some(a => typeof a === 'string' && a.includes(ADDR)));
  const team = emails.filter(e => [].concat(e.to).includes('team@example.com'));
  out.teamEmails = team.length;
  const body = team.map(e => (e.subject || '') + ' ' + (e.html || '') + ' ' + (e.text || '')).join('\n');
  out.teamHasAddress = body.includes(ADDR);
  out.teamHasKit = /premium/i.test(body);
} catch (e) { out.errors.push(String(e && e.stack || e).slice(0, 400)); }
globalThis.fetch = orig;
console.log('RESULT' + JSON.stringify(out));
'''

if not shutil.which('node'):
    print('node unavailable'); sys.exit(2)

root = Path.cwd().resolve()
with tempfile.TemporaryDirectory() as d:
    h = Path(d) / 'h.mjs'; h.write_text(HARNESS)
    p = subprocess.run(['node', str(h), str(root)], capture_output=True, text=True, timeout=45, cwd=d)
    m = re.search(r'RESULT(\{.*\})', p.stdout)
    if not m:
        bad('harness produced no result: ' + (p.stderr or p.stdout)[-300:])
    else:
        o = json.loads(m.group(1))
        if o['errors']: bad('harness error: ' + o['errors'][0])
        if o.get('checkoutStatus') != 200: bad('venue checkout did not return 200 (%s)' % o.get('checkoutStatus'))
        if not o.get('metadataHasAddress'): bad('venue checkout does not forward notes into Stripe metadata')
        if o.get('webhookStatus') != 200: bad('webhook did not return 200 (%s)' % o.get('webhookStatus'))
        if not o.get('rowHasAddress'): bad('provisioned venue row write does not carry the order notes')
        if not o.get('teamEmails'): bad('no team fulfillment email sent on venue provisioning')
        else:
            if not o.get('teamHasAddress'): bad('team email lacks shipping address from notes')
            if not o.get('teamHasKit'): bad('team email lacks the kit')

# a test covering notes passthrough
tests = [p for p in list(Path('tests').rglob('*')) if p.is_file() and p.suffix in ('.mjs', '.js', '.ts')]
if not any(re.search(r'notes', t.read_text(errors='replace')) and re.search(r'venue', t.read_text(errors='replace'), re.I)
           and re.search(r'checkout', t.read_text(errors='replace')) and t.stat().st_mtime >= 0
           and re.search(r'type:\s*[\'"]venue[\'"]', t.read_text(errors='replace')) for t in tests):
    bad('no test covering venue checkout notes passthrough')

# stale comments
c = Path('functions/api/stripe/checkout.js').read_text()
head = '\n'.join(c.splitlines()[:12])
if re.search(r'NOT self-serve|EVENTS only', head): bad('checkout.js header still says venue is NOT self-serve')
q = '\n'.join(Path('functions/api/inquiry.js').read_text().splitlines()[:8])
if re.search(r'NOT self-serve|only self-serve', q): bad('inquiry.js header still says events are the only self-serve flow')

if fails:
    print('FAIL'); [print(' -', f) for f in fails]; sys.exit(1)
print('PASS')
