#!/usr/bin/env python3
"""Oracle for our4cuts#170: event booth-link email must be sent once under concurrent duplicate webhook delivery.

Runs the real webhook handler (functions/api/stripe/webhook.js) under node with an in-process SQLite
(node:sqlite) standing in for D1, a mocked fetch (no network) and a locally signed Stripe event.
"""
import subprocess, sys, tempfile
from pathlib import Path

root = Path.cwd().resolve()
if not (root / 'functions/api/stripe/webhook.js').is_file():
    print('missing webhook.js'); sys.exit(1)

HARNESS = r"""
import { createRequire } from 'node:module';
import { createHmac, webcrypto } from 'node:crypto';
import { readdirSync, readFileSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
import path from 'node:path';
globalThis.crypto ??= webcrypto;
const root = process.argv[2];
const { DatabaseSync } = createRequire(import.meta.url)('node:sqlite');
const { onRequestPost } = await import(pathToFileURL(path.join(root, 'functions/api/stripe/webhook.js')).href);

function makeEnv() {
  const native = new DatabaseSync(':memory:');
  const files = readdirSync(path.join(root, 'migrations')).filter(f => f.endsWith('.sql')).sort();
  for (const f of files) { try { native.exec(readFileSync(path.join(root, 'migrations', f), 'utf8')); } catch (e) { /* partial migrations tolerated */ } }
  const db = { prepare(sql) { let args = []; return {
    bind(...v) { args = v; return this; },
    async run() { const r = native.prepare(sql).run(...args); return { success: true, meta: { changes: Number(r.changes) } }; },
    async first() { return native.prepare(sql).all(...args)[0] ?? null; },
    async all() { return { results: native.prepare(sql).all(...args) }; },
  }; }, async batch(stmts) { const out = []; for (const s of stmts) out.push(await s.run()); return out; }, exec: (s) => native.exec(s) };
  return { DB: db, native, STRIPE_SECRET_KEY: 'test-only', STRIPE_WEBHOOK_SECRET: 'test-webhook', RESEND_API_KEY: 'test-mail', ALERT_EMAIL: 'ops@example.test' };
}

let mails = 0, okMails = 0, failFirst = 0, delayMs = 0;
const realFetch = globalThis.fetch;
globalThis.fetch = async (url, init) => {
  const u = String(url);
  if (u.startsWith('https://api.resend.com/')) {
    let to = ''; try { to = JSON.stringify(JSON.parse(init.body).to); } catch (e) {}
    if (!to.includes('buyer@example.test')) return new Response(JSON.stringify({ id: 'ops' }), { status: 200 });
    mails++;
    if (delayMs) await new Promise(r => setTimeout(r, delayMs));
    if (failFirst > 0) { failFirst--; return new Response(JSON.stringify({ message: 'boom' }), { status: 500 }); }
    okMails++;
    return new Response(JSON.stringify({ id: 'mail_' + mails }), { status: 200 });
  }
  if (u.includes('stripe.com')) return new Response(JSON.stringify({ data: [], has_more: false }), { status: 200 });
  throw new Error('unexpected fetch ' + u);
};

function session(slug) {
  return { id: 'cs_' + slug, payment_status: 'paid', mode: 'payment', customer_email: 'buyer@example.test',
    metadata: { purchase_type: 'event', slug, plan: 'starter', lang: 'en' } };
}
async function deliver(env, object, id) {
  const body = JSON.stringify({ id, type: 'checkout.session.completed', data: { object } });
  const ts = Math.floor(Date.now() / 1000);
  const sig = createHmac('sha256', env.STRIPE_WEBHOOK_SECRET).update(`${ts}.${body}`).digest('hex');
  const res = await onRequestPost({ env, request: new Request('https://our4cuts.com/api/stripe/webhook', {
    method: 'POST', headers: { 'stripe-signature': `t=${ts},v1=${sig}` }, body }), waitUntil() {} });
  return res.status;
}
const results = {};
const quiet = console.log; console.log = () => {}; console.warn = () => {}; console.error = () => {}; console.info = () => {};

// 1. sanity: a single delivery sends one email and creates the event
{ const env = makeEnv(); mails = okMails = 0; delayMs = 0;
  const st = await deliver(env, session('solo-evt'), 'evt_solo');
  results.single = { status: st, mails, okMails, rows: env.native.prepare("SELECT count(*) c FROM events WHERE slug='solo-evt'").get().c }; }
// 2. concurrent duplicate deliveries (same event id and a different event id for the same order)
for (const [name, ids] of [['sameid', ['evt_dup', 'evt_dup']], ['diffid', ['evt_a', 'evt_b']]]) {
  const env = makeEnv(); mails = okMails = 0; delayMs = 80;
  const sts = await Promise.all(ids.map(id => deliver(env, session('dup-' + name), id)));
  delayMs = 0;
  results['concurrent_' + name] = { statuses: sts, mails, okMails, rows: env.native.prepare("SELECT count(*) c FROM events WHERE slug=?").get('dup-' + name).c };
  // follow-up redeliveries after the dust settles must not add mail
  const before = okMails; await deliver(env, session('dup-' + name), ids[0]); await deliver(env, session('dup-' + name), 'evt_late_' + name);
  results['concurrent_' + name].after_redelivery = okMails - before;
}
// 3. failed send is retryable: one email eventually reaches the buyer
{ const env = makeEnv(); mails = okMails = 0; delayMs = 0; failFirst = 1;
  const sts = [];
  for (let i = 0; i < 3; i++) sts.push(await deliver(env, session('retry-evt'), 'evt_retry'));
  results.retry = { statuses: sts, okMails };
  failFirst = 0; }
console.log = quiet;
console.log(JSON.stringify(results));
process.exit(0);
"""

with tempfile.TemporaryDirectory() as d:
    h = Path(d) / 'harness.mjs'
    h.write_text(HARNESS)
    r = subprocess.run(['node', '--no-warnings', str(h), str(root)], capture_output=True, text=True, timeout=50, cwd=d)
import json
fails = []
try:
    res = json.loads(r.stdout.strip().splitlines()[-1])
except Exception:
    print('harness failed:', (r.stdout + r.stderr)[-500:]); sys.exit(1)
s = res['single']
if s['rows'] != 1: fails.append(f"single delivery did not create exactly one event row: {s}")
if s['okMails'] != 1: fails.append(f"single delivery must send exactly one email: {s}")
for k in ('concurrent_sameid', 'concurrent_diffid'):
    c = res[k]
    if c['rows'] != 1: fails.append(f'{k}: order duplicated {c}')
    if c['okMails'] != 1 or c['mails'] > 1: fails.append(f'{k}: buyer email sent {c["mails"]} times under concurrent delivery (expected exactly 1): {c}')
    if c['after_redelivery'] != 0: fails.append(f'{k}: redelivery after success sent another email')
    if not any(x == 200 for x in c['statuses']): fails.append(f'{k}: no concurrent delivery was acknowledged: {c}')
rt = res['retry']
if rt['okMails'] != 1: fails.append(f'failed send was not recovered by retry with exactly one delivered email: {rt}')
if fails: print('FAIL'); print('\n'.join(fails)); sys.exit(1)
print('PASS')
