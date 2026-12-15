import test from 'node:test';
import assert from 'node:assert/strict';
import { createHmac } from 'node:crypto';
import { onRequestPost as checkout } from '../functions/api/stripe/checkout.js';
import { onRequestPost as webhook } from '../functions/api/stripe/webhook.js';

test('venue notes reach Stripe, the venue row and team fulfillment email', async () => {
  const oldFetch = globalThis.fetch;
  const notes = 'Venue type: Cafe\nLocation: LA\nDevices: 1\nShipping address: Kim, 123 Main St, LA CA 90001\nPayment preference: Card\nPhone: 555-0100\nNotes: <ring bell>';
  const env = {
    STRIPE_SECRET_KEY: 'sk_test_local', STRIPE_WEBHOOK_SECRET: 'whsec_local',
    RESEND_API_KEY: 're_test', ORDER_EMAIL: 'team@example.com',
  };
  let metadata;
  const emails = [];
  const writes = [];
  env.DB = { prepare(sql) { return {
    bind(...args) { this.args = args; return this; },
    async first() { return null; },
    async run() { writes.push({ sql, args: this.args }); return { meta: { changes: 1 } }; },
  }; } };
  globalThis.fetch = async (url, opts) => {
    if (String(url).includes('api.stripe.com')) {
      const params = new URLSearchParams(opts.body);
      metadata = Object.fromEntries([...params].filter(([k]) => k.startsWith('metadata['))
        .map(([k, v]) => [k.slice(9, -1), v]));
      return Response.json({ id: 'cs_venue', url: 'https://checkout.stripe.com/test' });
    }
    emails.push(JSON.parse(opts.body));
    return Response.json({ id: 'email_test' });
  };
  try {
    const response = await checkout({ env, request: new Request('https://our4cuts.com/api/stripe/checkout', {
      method: 'POST', body: JSON.stringify({ type: 'venue', name: 'Cafe', plan: 'standard',
        billing: 'monthly', kit: 'premium', notes: `  ${notes}  `, customer_email: 'buyer@example.com' }),
    }) });
    assert.equal(response.status, 200);
    assert.equal(metadata.notes, notes);
    assert.equal(metadata.kit_qty, '1');
    const raw = JSON.stringify({ id: 'evt_venue', type: 'checkout.session.completed', data: { object: {
      id: 'cs_venue', mode: 'subscription', payment_status: 'paid', customer: 'cus_venue',
      subscription: 'sub_venue', customer_email: 'buyer@example.com', metadata,
    } } });
    const t = Math.floor(Date.now() / 1000);
    const sig = createHmac('sha256', env.STRIPE_WEBHOOK_SECRET).update(`${t}.${raw}`).digest('hex');
    const result = await webhook({ env, request: new Request('https://our4cuts.com/api/stripe/webhook', {
      method: 'POST', headers: { 'Stripe-Signature': `t=${t},v1=${sig}` }, body: raw,
    }) });
    assert.equal(result.status, 200);
    const insert = writes.find(w => w.sql.includes('INSERT INTO venues'));
    assert.match(insert.sql, /plan, notes, subscription_status/);
    assert.equal(insert.args[7], notes);
    const team = emails.find(e => e.to === env.ORDER_EMAIL);
    assert.match(team.html, /premium x 1/);
    assert.match(team.html, /Shipping address: Kim, 123 Main St, LA CA 90001/);
    assert.match(team.html, /&lt;ring bell&gt;/);
    assert.ok(emails.some(e => e.to === 'buyer@example.com'));
  } finally { globalThis.fetch = oldFetch; }
});
