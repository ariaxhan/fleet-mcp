#!/usr/bin/env python3
"""Oracle for our4cuts#174: Spanish checkouts get the Spanish success page and Spanish booth-link email.
Runs the real Pages Functions under node with stubbed fetch and a fake D1 (stdlib python, offline)."""
import json, shutil, subprocess, sys, tempfile
from pathlib import Path

if not shutil.which('node'):
    print('FAIL: node not available'); sys.exit(1)
tree = Path.cwd()
for f in ('functions/api/stripe/checkout.js', 'functions/api/stripe/webhook.js'):
    if not (tree / f).is_file():
        print('FAIL: missing ' + f); sys.exit(1)

HARNESS = r'''
import { pathToFileURL } from "node:url";
import { createHmac } from "node:crypto";
const root = process.argv[2];
const checkout = await import(pathToFileURL(root + "/functions/api/stripe/checkout.js").href);
const webhook = await import(pathToFileURL(root + "/functions/api/stripe/webhook.js").href);
const out = { checkout: {}, webhook: {} };
const realFetch = globalThis.fetch;
let sent = [];
globalThis.fetch = async (url, init) => {
  const u = String(url);
  if (u.includes("api.stripe.com")) {
    sent.push({ url: u, body: Object.fromEntries(new URLSearchParams(String(init.body || ""))) });
    return new Response(JSON.stringify({ id: "cs_test_1", url: "https://stripe.test/pay" }), { status: 200 });
  }
  if (u.includes("api.resend.com")) {
    sent.push({ url: u, body: JSON.parse(init.body) });
    return new Response(JSON.stringify({ id: "em_1" }), { status: 200 });
  }
  throw new Error("unexpected network call " + u);
};
const env = { STRIPE_SECRET_KEY: "sk_test_x", STRIPE_WEBHOOK_SECRET: "whsec_oracle" };
async function co(payload) {
  sent = [];
  const req = new Request("https://our4cuts.test/api/stripe/checkout", {
    method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(payload) });
  const res = await checkout.onRequestPost({ request: req, env });
  return { status: res.status, stripe: sent.find((s) => s.url.includes("stripe")) };
}
for (const lang of ["es", "ko", "en"]) {
  const r = await co({ type: "event", plan: "starter", name: "Boda Test", lang, customer_email: "a@b.co" });
  out.checkout["event-" + lang] = { status: r.status, success: r.stripe?.body.success_url, lang: r.stripe?.body["metadata[lang]"] };
}
{
  const r = await co({ type: "clubs", billing: "monthly", name: "Club Test", lang: "es" });
  out.checkout["clubs-es"] = { status: r.status, success: r.stripe?.body.success_url, lang: r.stripe?.body["metadata[lang]"] };
}

function fakeDb() {
  return { prepare(sql) { return { bind() { return {
    run: async () => ({ meta: { changes: 1 } }),
    first: async () => (/link_emailed_at/.test(sql) && /SELECT/i.test(sql)
      ? { customer_email: "buyer@example.com", link_emailed_at: null } : null),
    all: async () => ({ results: [] }) }; } }; } };
}
async function hook(lang) {
  sent = [];
  const event = { id: "evt_" + lang, type: "checkout.session.completed", data: { object: {
    id: "cs_" + lang, payment_status: "paid", mode: "payment", customer_details: { email: "buyer@example.com" },
    metadata: { purchase_type: "event", slug: "boda-" + lang, event_name: "Boda", lang, plan: "starter", gallery_hrs: "48" } } } };
  const raw = JSON.stringify(event); const t = Math.floor(Date.now() / 1000);
  const sig = createHmac("sha256", "whsec_oracle").update(t + "." + raw).digest("hex");
  const req = new Request("https://our4cuts.test/api/stripe/webhook", { method: "POST",
    headers: { "Stripe-Signature": `t=${t},v1=${sig}` }, body: raw });
  const res = await webhook.onRequestPost({ request: req, env: { ...env, DB: fakeDb(), RESEND_API_KEY: "re_x" } });
  const mail = sent.find((s) => s.url.includes("resend") && String(s.body.to).includes("buyer@example.com"));
  return { status: res.status, html: mail?.body.html || "", subject: mail?.body.subject || "" };
}
for (const lang of ["es", "en"]) {
  const r = await hook(lang);
  out.webhook[lang] = { status: r.status, htmlLang: (r.html.match(/<html lang="([^"]+)"/) || [])[1] || null, subject: r.subject, hasMail: !!r.html };
}
console.log(JSON.stringify(out));
globalThis.fetch = realFetch;
'''

with tempfile.TemporaryDirectory() as d:
    h = Path(d) / 'harness.mjs'
    h.write_text(HARNESS)
    r = subprocess.run(['node', str(h), str(tree)], capture_output=True, text=True, timeout=50, cwd=d)
if r.returncode != 0:
    print('FAIL: harness error: ' + (r.stderr or r.stdout)[-500:]); sys.exit(1)
try:
    out = json.loads(r.stdout.strip().splitlines()[-1])
except Exception:
    print('FAIL: harness produced no result: ' + r.stdout[-300:] + r.stderr[-300:]); sys.exit(1)

fails = []
c = out['checkout']
for k in ('event-es', 'clubs-es'):
    if c[k]['status'] != 200:
        fails.append(f'{k}: checkout returned {c[k]["status"]}')
        continue
    if '/es/order/success' not in (c[k]['success'] or ''):
        fails.append(f'{k}: success_url is not the Spanish page: {c[k]["success"]}')
    if c[k]['lang'] != 'es':
        fails.append(f'{k}: metadata[lang] is {c[k]["lang"]!r}, expected es')
# existing locales must keep working
if '/ko/order/success' not in (c['event-ko']['success'] or '') or c['event-ko']['lang'] != 'ko':
    fails.append('Korean checkout regressed')
en = c['event-en']['success'] or ''
if '/order/success' not in en or '/ko/' in en or '/es/' in en or c['event-en']['lang'] != 'en':
    fails.append('English checkout regressed')
w = out['webhook']
if w['es']['status'] != 200 or not w['es']['hasMail']:
    fails.append('es webhook did not deliver a booth-link email: ' + json.dumps(w['es']))
elif w['es']['htmlLang'] != 'es':
    fails.append('booth-link email for a Spanish purchase is not Spanish (html lang=%r)' % w['es']['htmlLang'])
if w['en']['htmlLang'] != 'en':
    fails.append('English booth-link email regressed')
if w['es']['hasMail'] and w['en']['hasMail'] and w['es']['subject'] == w['en']['subject']:
    fails.append('Spanish and English emails have the same subject')

if fails:
    print('FAIL'); print('\n'.join(fails)); sys.exit(1)
print('PASS')
