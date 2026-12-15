import test from 'node:test';
import assert from 'node:assert/strict';
import { createHmac } from 'node:crypto';
import { onRequestPost as checkout } from '../functions/api/stripe/checkout.js';
import { onRequestPost as webhook } from '../functions/api/stripe/webhook.js';

for (const kit of ['basic', 'premium', null]) {
  test(`venue notes reach metadata, row and fulfillment email (${kit})`, async () => {
    const originalFetch = globalThis.fetch;
    const writes = [], emails = [];
    let metadata;
    const notes = 'Venue type: Cafe\nLocation: LA\nDevices: 1\nShipping address: Kim, 123 Main St, LA CA 90001\nPayment preference: card\nPhone: 555-0100\nNotes: <ring bell>';
    globalThis.fetch = async (url, options) => {
      if (String(url).includes('api.stripe.com')) {
        const params = new URLSearchParams(options.body);
        metadata = Object.fromEntries([...params].filter(([k]) => k.startsWith('metadata['))
          .map(([k, v]) => [k.slice(9, -1), v]));
        return Response.json({ id: 'cs_local', url: 'https://checkout.stripe.com/local' });
      }
      assert.equal(String(url), 'https://api.resend.com/emails');
      emails.push(JSON.parse(options.body));
      return Response.json({ id: 'email_local' });
    };
    const env = {
      STRIPE_SECRET_KEY: 'sk_test_local', STRIPE_WEBHOOK_SECRET: 'whsec_local',
      RESEND_API_KEY: 're_local', ORDER_EMAIL: 'team@example.com',
      DB: { prepare(sql) { return {
        bind(...args) { this.args = args; return this; },
        async first() { return null; },
        async run() { writes.push({ sql, args: this.args }); return { meta: { changes: 1 } }; },
      }; } },
    };
    try {
      const response = await checkout({ env, request: new Request('https://our4cuts.com/api/stripe/checkout', {
        method: 'POST', body: JSON.stringify({ type: 'venue', plan: 'standard', billing: 'monthly',
          kit, name: 'Cafe', customer_email: 'buyer@example.com', notes: `  ${notes}  ` }),
      }) });
      assert.equal(response.status, 200);
      assert.equal(metadata.notes, notes);
      if (kit) assert.equal(metadata.kit_qty, '1');
      const raw = JSON.stringify({ id: 'evt_local', type: 'checkout.session.completed', data: { object: {
        id: 'cs_local', mode: 'subscription', payment_status: 'paid', customer: 'cus_local',
        subscription: 'sub_local', customer_email: 'buyer@example.com', metadata,
      } } });
      const t = Math.floor(Date.now() / 1000);
      const sig = createHmac('sha256', env.STRIPE_WEBHOOK_SECRET).update(`${t}.${raw}`).digest('hex');
      const fulfilled = await webhook({ env, request: new Request('https://our4cuts.com/api/stripe/webhook', {
        method: 'POST', headers: { 'Stripe-Signature': `t=${t},v1=${sig}` }, body: raw,
      }) });
      assert.equal(fulfilled.status, 200);
      const insert = writes.find(w => w.sql.includes('INSERT INTO venues'));
      assert.match(insert.sql, /plan, notes,/);
      assert.equal(insert.args[7], notes);
      const summary = emails.find(e => e.to === 'team@example.com');
      assert.ok(summary);
      assert.ok(summary.html.includes('123 Main St, LA CA 90001'));
      assert.ok(summary.html.includes('&lt;ring bell&gt;'));
      assert.ok(summary.html.includes(kit ? `${kit}, qty 1` : 'none'));
      assert.equal(emails.filter(e => e.to === 'buyer@example.com').length, 1);
    } finally { globalThis.fetch = originalFetch; }
  });
}
