import test from 'node:test';
import assert from 'node:assert/strict';
import { createHmac } from 'node:crypto';
import { onRequestPost as checkout } from '../functions/api/stripe/checkout.js';
import { onRequestPost as webhook } from '../functions/api/stripe/webhook.js';

for (const kit of ['basic', 'premium', null]) {
  test(`venue ${kit || 'no kit'} checkout preserves notes through metadata, row, and team email`, async () => {
    const originalFetch = globalThis.fetch;
    const writes = [];
    const emails = [];
    let params;
    const env = {
      STRIPE_SECRET_KEY: 'sk_test', STRIPE_WEBHOOK_SECRET: 'whsec_test',
      RESEND_API_KEY: 're_test', ORDER_EMAIL: 'team@example.com',
      DB: { prepare(sql) { return {
        bind(...args) { this.args = args; return this; },
        async first() { return null; },
        async run() { writes.push({ sql, args: this.args }); return { meta: { changes: 1 } }; },
      }; } },
    };
    globalThis.fetch = async (url, opts) => {
      if (url.includes('api.stripe.com')) {
        params = new URLSearchParams(opts.body);
        return Response.json({ id: 'cs_order', url: 'https://checkout.stripe.com/test' });
      }
      emails.push(JSON.parse(opts.body));
      return Response.json({ id: 'email_test' });
    };
    const notes = 'Venue type: Cafe\nLocation: LA\nDevices: 2\nShipping: Alice, 123 Main St, LA CA 90001\nPayment pref: card\nPhone: 555-0100\nNotes: <ring bell>';
    try {
      const response = await checkout({ env, request: new Request('https://our4cuts.com/api/stripe/checkout', {
        method: 'POST', body: JSON.stringify({ type: 'venue', name: 'Cafe', plan: 'standard', billing: 'monthly', kit, notes: `  ${notes}  ` }),
      }) });
      assert.equal(response.status, 200);
      assert.equal(params.get('metadata[notes]'), notes);
      if (kit) {
        assert.equal(params.get('metadata[kit_qty]'), params.get('line_items[1][quantity]'));
      }
      const metadata = Object.fromEntries([...params].filter(([key]) => key.startsWith('metadata['))
        .map(([key, value]) => [key.slice(9, -1), value]));
      // Missing customer email must not prevent the team receiving shipping details.
      const event = { id: 'evt_order', type: 'checkout.session.completed', data: { object: {
        id: 'cs_order', mode: 'subscription', payment_status: 'paid', customer: 'cus_order', subscription: 'sub_order', metadata,
      } } };
      const raw = JSON.stringify(event);
      const t = Math.floor(Date.now() / 1000);
      const sig = createHmac('sha256', env.STRIPE_WEBHOOK_SECRET).update(`${t}.${raw}`).digest('hex');
      const result = await webhook({ env, request: new Request('https://our4cuts.com/api/stripe/webhook', {
        method: 'POST', body: raw, headers: { 'Stripe-Signature': `t=${t},v1=${sig}` },
      }) });
      assert.equal(result.status, 200);
      const insert = writes.find(({ sql }) => sql.includes('INSERT INTO venues'));
      assert.match(insert.sql, /plan, notes, subscription_status/);
      assert.equal(insert.args[7], notes);
      assert.equal(emails.length, 1);
      assert.equal(emails[0].to, 'team@example.com');
      assert.match(emails[0].html, /Shipping: Alice, 123 Main St, LA CA 90001/);
      assert.match(emails[0].html, /&lt;ring bell&gt;/);
      assert.ok(emails[0].html.includes(kit ? `${kit}, qty 1` : '>none<'));
    } finally { globalThis.fetch = originalFetch; }
  });
}

test('venue checkout bounds notes and ignores non-string notes', async () => {
  const originalFetch = globalThis.fetch;
  let params;
  globalThis.fetch = async (_url, opts) => {
    params = new URLSearchParams(opts.body);
    return Response.json({ url: 'https://checkout.stripe.com/test' });
  };
  try {
    for (const notes of ['x'.repeat(600), '   ', { shipping: 'invalid' }]) {
      const response = await checkout({
        env: { STRIPE_SECRET_KEY: 'sk_test', STRIPE_WEBHOOK_SECRET: 'whsec_test' },
        request: new Request('https://our4cuts.com/api/stripe/checkout', { method: 'POST', body: JSON.stringify({
          type: 'venue', name: 'Cafe', plan: 'light', billing: 'annual', notes,
        }) }),
      });
      assert.equal(response.status, 200);
      assert.equal(params.get('metadata[notes]'), typeof notes === 'string' && notes.trim() ? 'x'.repeat(480) : null);
    }
  } finally { globalThis.fetch = originalFetch; }
});
