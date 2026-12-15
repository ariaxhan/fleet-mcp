import test from 'node:test';
import assert from 'node:assert/strict';
import { createHmac } from 'node:crypto';
import { onRequestPost as checkout } from '../functions/api/stripe/checkout.js';
import { onRequestPost as webhook } from '../functions/api/stripe/webhook.js';

for (const kit of ['basic', 'premium', null]) {
  test(`venue ${kit || 'no kit'} notes reach Stripe, D1 and team fulfillment email`, async () => {
    const notes = 'Venue type: Cafe\nLocation: LA\nDevices: 2\nShipping: Jane, 123 Main St, Los Angeles CA 90001\nPhone: 555-0100\nNotes: <fragile> & urgent';
    const writes = [], emails = [];
    let params;
    const oldFetch = globalThis.fetch;
    globalThis.fetch = async (url, opts) => {
      if (String(url).includes('api.stripe.com')) {
        params = new URLSearchParams(opts.body);
        return Response.json({ id: 'cs_local', url: 'https://checkout.example/session' });
      }
      assert.equal(String(url), 'https://api.resend.com/emails');
      emails.push(JSON.parse(opts.body));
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
      const result = await checkout({ env, request: new Request('https://our4cuts.com/api/stripe/checkout', {
        method: 'POST', body: JSON.stringify({ type: 'venue', name: 'Cafe', plan: 'standard', billing: 'monthly', kit, notes: `  ${notes}  ` }),
      }) });
      assert.equal(result.status, 200);
      assert.equal(params.get('metadata[notes]'), notes);
      assert.equal(params.get('metadata[kit_qty]'), kit ? '1' : null);
      const metadata = Object.fromEntries([...params].filter(([key]) => key.startsWith('metadata[')).map(([key, value]) => [key.slice(9, -1), value]));
      const event = { id: `evt_${kit}`, type: 'checkout.session.completed', data: { object: {
        id: 'cs_local', mode: 'subscription', payment_status: 'paid', customer: 'cus_local', subscription: 'sub_local', metadata,
        // No buyer email: fulfillment must still reach the team.
      } } };
      const raw = JSON.stringify(event), t = Math.floor(Date.now() / 1000);
      const sig = createHmac('sha256', env.STRIPE_WEBHOOK_SECRET).update(`${t}.${raw}`).digest('hex');
      const response = await webhook({ env, request: new Request('https://our4cuts.com/api/stripe/webhook', {
        method: 'POST', headers: { 'Stripe-Signature': `t=${t},v1=${sig}` }, body: raw,
      }) });
      assert.equal(response.status, 200);
      const insert = writes.find(({ sql }) => sql.includes('INSERT INTO venues'));
      assert.match(insert.sql, /plan, notes,/);
      assert.equal(insert.args[7], notes);
      assert.equal(emails.length, 1);
      assert.equal(emails[0].to, 'team@example.com');
      assert.match(emails[0].html, /Jane, 123 Main St, Los Angeles CA 90001/);
      assert.match(emails[0].html, /&lt;fragile&gt; &amp; urgent/);
      assert.ok(emails[0].html.includes(kit ? `${kit} x1` : 'none'));
    } finally { globalThis.fetch = oldFetch; }
  });
}
