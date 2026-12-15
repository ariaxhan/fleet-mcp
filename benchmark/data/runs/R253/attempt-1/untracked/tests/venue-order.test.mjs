import test from 'node:test';
import assert from 'node:assert/strict';
import { createHmac } from 'node:crypto';
import { onRequestPost as checkout } from '../functions/api/stripe/checkout.js';
import { onRequestPost as webhook } from '../functions/api/stripe/webhook.js';

test('venue notes reach Stripe, the venue row, and team fulfillment email', async () => {
  const oldFetch = globalThis.fetch;
  const writes = [];
  const emails = [];
  let metadata;
  const notes = 'Venue type: Cafe\nLocation: LA\nDevices: 1\nShipping: 123 Main St <Suite 2>\nPayment pref: card\nPhone: 555-0100\nNotes: Side door';
  const env = {
    STRIPE_SECRET_KEY: 'sk_test_local', STRIPE_WEBHOOK_SECRET: 'whsec_local',
    RESEND_API_KEY: 're_test', ORDER_EMAIL: 'team@example.com',
    DB: { prepare(sql) { return {
      bind(...args) { this.args = args; return this; },
      async first() { return null; },
      async run() { writes.push({ sql, args: this.args }); return { meta: { changes: 1 } }; },
    }; } },
  };
  globalThis.fetch = async (url, opts) => {
    if (String(url).includes('api.stripe.com')) {
      const params = new URLSearchParams(opts.body);
      metadata = Object.fromEntries([...params].filter(([key]) => key.startsWith('metadata['))
        .map(([key, value]) => [key.slice(9, -1), value]));
      assert.equal(params.get('line_items[1][quantity]'), '1');
      return Response.json({ id: 'cs_local', url: 'https://checkout.stripe.test/local' });
    }
    assert.equal(String(url), 'https://api.resend.com/emails');
    emails.push(JSON.parse(opts.body));
    return Response.json({ id: 'email_local' });
  };
  try {
    const response = await checkout({ env, request: new Request('https://example.com/api/stripe/checkout', {
      method: 'POST', body: JSON.stringify({ type: 'venue', name: 'Cafe', customer_email: 'buyer@example.com',
        plan: 'standard', billing: 'monthly', kit: 'premium', notes: `  ${notes}  ` }),
    }) });
    assert.equal(response.status, 200);
    assert.equal(metadata.notes, notes);
    assert.equal(metadata.kit_qty, '1');
    const event = { id: 'evt_local', type: 'checkout.session.completed', data: { object: {
      id: 'cs_local', mode: 'subscription', payment_status: 'paid', customer: 'cus_local',
      subscription: 'sub_local', customer_email: 'buyer@example.com', metadata,
    } } };
    const raw = JSON.stringify(event);
    const t = Math.floor(Date.now() / 1000);
    const sig = createHmac('sha256', env.STRIPE_WEBHOOK_SECRET).update(`${t}.${raw}`).digest('hex');
    const result = await webhook({ env, request: new Request('https://example.com/api/stripe/webhook', {
      method: 'POST', headers: { 'Stripe-Signature': `t=${t},v1=${sig}` }, body: raw,
    }) });
    assert.equal(result.status, 200);
    const insert = writes.find(({ sql }) => sql.includes('INSERT INTO venues'));
    assert.match(insert.sql, /plan, notes,/);
    assert.equal(insert.args[7], notes);
    const team = emails.find(email => email.to === 'team@example.com');
    assert.match(team.html, /premium, qty 1/);
    assert.match(team.html, /Shipping: 123 Main St &lt;Suite 2&gt;/);
    assert.match(team.html, /Phone: 555-0100/);
    assert.equal(emails.length, 2);
  } finally { globalThis.fetch = oldFetch; }
});
