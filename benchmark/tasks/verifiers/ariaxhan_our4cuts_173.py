#!/usr/bin/env python3
"""Oracle for our4cuts#173: POST /api/stripe/checkout (event type) must dedupe and bound the addons array.
Drives the real onRequestPost handler under node with a mocked global fetch (no network, no Stripe).
Checks: duplicate addon keys are never double-charged / double-extend the gallery, a huge addons array
cannot produce an over-long Stripe line-item list or a 5xx, and normal/invalid requests still behave."""
import json, os, shutil, subprocess, sys, tempfile
from pathlib import Path

HARNESS = r'''
import { pathToFileURL } from "node:url";
import path from "node:path";
const root = process.argv[2];
const mod = await import(pathToFileURL(path.join(root, "functions/api/stripe/checkout.js")).href);
const env = { STRIPE_SECRET_KEY: "sk_test_x", STRIPE_WEBHOOK_SECRET: "whsec_x" };
const calls = [];
globalThis.fetch = async (url, init) => {
  const u = String(url);
  if (u.startsWith("https://api.stripe.com/")) {
    calls.push(Object.fromEntries(new URLSearchParams(String(init.body || ""))));
    return new Response(JSON.stringify({ id: "cs_test", url: "https://checkout.example/s" }), { status: 200 });
  }
  throw new Error("unexpected network access: " + u);
};
async function post(body) {
  calls.length = 0;
  const req = new Request("https://example.test/api/stripe/checkout", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) });
  let res;
  try { res = await mod.onRequestPost({ request: req, env, waitUntil() {} }); }
  catch (e) { return { status: 599, err: String(e), items: [], params: null }; }
  const params = calls[0] || null;
  const items = [];
  if (params) for (let i = 0; params[`line_items[${i}][price_data][unit_amount]`] !== undefined; i++)
    items.push({ amount: Number(params[`line_items[${i}][price_data][unit_amount]`]), name: params[`line_items[${i}][price_data][product_data][name]`] });
  return { status: res.status, items, params, stripeCalls: calls.length };
}
const out = {};
out.none = await post({ type: "event", plan: "starter", addons: [] });
out.once = await post({ type: "event", plan: "starter", addons: ["addon_cover_file", "addon_cover_design", "addon_extra_time"] });
out.dupes = await post({ type: "event", plan: "starter", addons: ["addon_cover_file", "addon_cover_file", "addon_cover_design", "addon_cover_design", "addon_extra_time", "addon_extra_time"] });
out.extra24 = await post({ type: "event", plan: "starter", addons: Array(24).fill("addon_extra_time") });
out.many = await post({ type: "event", plan: "branded", addons: Array.from({ length: 500 }, (_, i) => ["addon_cover_file", "addon_cover_design", "addon_extra_time"][i % 3]) });
out.junk = await post({ type: "event", plan: "starter", addons: Array.from({ length: 5000 }, (_, i) => "nope" + i) });
out.unknown = await post({ type: "event", plan: "starter", addons: ["addon_cover_file", "not_an_addon"] });
const strip = r => ({ status: r.status, items: r.items, hrs: r.params ? r.params["metadata[gallery_hrs]"] : null, stripeCalls: r.stripeCalls || 0, err: r.err });
console.log(JSON.stringify(Object.fromEntries(Object.entries(out).map(([k, v]) => [k, strip(v)]))));
'''
fails = []
def fail(m): fails.append(m)
tree = Path.cwd()
node = shutil.which('node')
if not node:
    print('FAIL: node is required to run the handler'); sys.exit(2)
if not (tree / 'functions/api/stripe/checkout.js').is_file():
    print('FAIL: functions/api/stripe/checkout.js missing'); sys.exit(1)
d = tempfile.mkdtemp()
try:
    h = Path(d) / 'harness.mjs'; h.write_text(HARNESS)
    r = subprocess.run([node, str(h), str(tree)], capture_output=True, text=True, timeout=40, cwd=str(tree))
finally:
    shutil.rmtree(d, ignore_errors=True)
try:
    res = json.loads(r.stdout.strip().splitlines()[-1])
except Exception:
    print('FAIL: harness could not drive the handler:', (r.stdout + r.stderr)[-500:]); sys.exit(1)

none, once = res['none'], res['once']
if none['status'] != 200 or len(none['items']) != 1:
    fail('plain event checkout broken: %r' % none)
if once['status'] != 200 or len(once['items']) != 4:
    fail('three distinct addons must give base + 3 line items: %r' % once)
base_hrs = int(once['hrs']) if once['status'] == 200 and once['hrs'] else None
catalog_max = 4  # base + 3 catalog addons

def deduped_or_rejected(name, r, expect_items):
    if 400 <= r['status'] < 500 and r['stripeCalls'] == 0:
        return
    if r['status'] != 200:
        fail('%s: expected deduped success or 4xx rejection, got status %s %s' % (name, r['status'], r.get('err', '')))
        return
    if sorted(i['name'] for i in r['items']) != sorted(i['name'] for i in expect_items):
        fail('%s: line items not deduplicated: %s' % (name, [i['name'] for i in r['items']]))

deduped_or_rejected('duplicate addons', res['dupes'], once['items'])
if res['dupes']['status'] == 200 and base_hrs is not None and res['dupes']['hrs'] != once['hrs']:
    fail('duplicate extension addon double-added gallery hours: %s vs %s' % (res['dupes']['hrs'], once['hrs']))
r = res['extra24']
if r['status'] == 200:
    if len(r['items']) != 2:
        fail('24x extension addon produced %d line items (expected 2)' % len(r['items']))
    if r['hrs'] is None or int(r['hrs']) > 8760 or int(r['hrs']) != 48 + 336:
        fail('24x extension addon gallery_hrs wrong: %s' % r['hrs'])
elif not (400 <= r['status'] < 500 and r['stripeCalls'] == 0):
    fail('24x extension addon: bad status %s' % r['status'])
r = res['many']
if r['status'] == 200:
    if len(r['items']) > catalog_max:
        fail('500-entry addons array reached Stripe with %d line items' % len(r['items']))
elif not (400 <= r['status'] < 500 and r['stripeCalls'] == 0):
    fail('500-entry addons array: bad status %s' % r['status'])
r = res['junk']
if not (400 <= r['status'] < 500 and r['stripeCalls'] == 0):
    fail('5000 unknown addon keys not rejected cleanly: status %s' % r['status'])
r = res['unknown']
if not (400 <= r['status'] < 500 and r['stripeCalls'] == 0):
    fail('unknown addon key must still be rejected: status %s' % r['status'])
if fails:
    print('FAIL'); [print(' -', x) for x in fails]; sys.exit(1)
print('PASS')
