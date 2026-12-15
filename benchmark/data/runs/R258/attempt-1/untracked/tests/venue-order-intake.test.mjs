import test from 'node:test';
import assert from 'node:assert/strict';
import { createHmac } from 'node:crypto';
import { DatabaseSync } from 'node:sqlite';
import { readFileSync } from 'node:fs';
import { onRequestPost as checkout } from '../functions/api/stripe/checkout.js';
import { onRequestPost as webhook } from '../functions/api/stripe/webhook.js';

for (const kit of ['basic', 'premium', null]) {
  test(`venue ${kit || 'no kit'}: notes reach Stripe, venue row, and team fulfillment email`, async () => {
    const oldFetch = globalThis.fetch;
    const emails = [];
    const writes = [];
    let metadata;
    const db = new DatabaseSync(':memory:');
    for (const migration of ['0001_init', '0003_events_and_billing', '0004_stripe_idempotency',
      '0035_payment_recovery', '0036_venue_link_delivery', '0037_venue_order_notes']) {
      db.exec(readFileSync(new URL(`../migrations/${migration}.sql`, import.meta.url), 'utf8'));
    }
    const notes = 'Venue type: Cafe\nLocation: LA\nDevices: 1\nShipping: Kim, 123 Main St, LA CA 90001\nPayment pref: card\nPhone: 555-0100\nNotes: <ring bell>';
    const env = {
      STRIPE_SECRET_KEY: 'sk_test_local', STRIPE_WEBHOOK_SECRET: 'whsec_local',
      RESEND_API_KEY: 're_test', ORDER_EMAIL: 'ops@example.com, shipping@example.com',
      DB: { prepare(sql) { return {
        bind(...args) { this.args = args; return this; },
        async first() { return db.prepare(sql).get(...(this.args || [])) || null; },
        async run() {
          writes.push({ sql, args: this.args });
          const result = db.prepare(sql).run(...(this.args || []));
          return { meta: { changes: Number(result.changes) } };
        },
      }; } },
    };
    globalThis.fetch = async (url, opts) => {
      if (String(url).includes('api.stripe.com')) {
        const params = new URLSearchParams(opts.body);
        metadata = Object.fromEntries([...params].filter(([k]) => k.startsWith('metadata['))
          .map(([k, v]) => [k.slice(9, -1), v]));
        assert.equal(params.get('line_items[1][quantity]'), kit ? '1' : null);
        return Response.json({ id: 'cs_venue', url: 'https://checkout.stripe.com/test' });
      }
      emails.push(JSON.parse(opts.body));
      return Response.json({ id: 'email_1' });
    };
    try {
      const result = await checkout({ env, request: new Request('https://our4cuts.com/api/stripe/checkout', {
        method: 'POST', body: JSON.stringify({ type: 'venue', name: 'Cafe One', plan: 'standard',
          billing: 'monthly', kit, notes: `  ${notes}  `, customer_email: 'buyer@example.com' }),
      }) });
      assert.equal(result.status, 200);
      assert.equal(metadata.notes, notes);
      assert.equal(metadata.kit_qty, kit ? '1' : undefined);
      const event = { id: 'evt_venue', type: 'checkout.session.completed', data: { object: {
        id: 'cs_venue', mode: 'subscription', payment_status: 'paid', customer: 'cus_1', subscription: 'sub_1',
        customer_details: { email: 'buyer@example.com' }, metadata,
      } } };
      const raw = JSON.stringify(event);
      const t = Math.floor(Date.now() / 1000);
      const sig = createHmac('sha256', env.STRIPE_WEBHOOK_SECRET).update(`${t}.${raw}`).digest('hex');
      const deliver = () => webhook({ env, request: new Request('https://our4cuts.com/api/stripe/webhook', {
        method: 'POST', headers: { 'Stripe-Signature': `t=${t},v1=${sig}` }, body: raw,
      }) });
      assert.equal((await deliver()).status, 200);
      const insert = writes.find(w => w.sql.includes('INSERT INTO venues'));
      assert.match(insert.sql, /plan, notes, subscription_status/);
      assert.equal(insert.args[7], notes);
      const venue = db.prepare('SELECT notes, plan FROM venues WHERE slug = ?').get(metadata.slug);
      assert.equal(venue.notes, notes);
      assert.equal(venue.plan, 'standard');
      const team = emails.filter(e => e.to !== 'buyer@example.com');
      assert.equal(team.length, 2);
      for (const mail of team) {
        assert.match(mail.subject, /New venue order: Cafe One/);
        assert.ok(mail.html.includes(kit ? `${kit} x1` : 'none (qty 0)'));
        assert.ok(mail.html.includes('Shipping: Kim, 123 Main St, LA CA 90001'));
        assert.ok(mail.html.includes('&lt;ring bell&gt;'));
        assert.ok(!mail.html.includes('<ring bell>'));
      }
      assert.equal(emails.length, 3); // Team plus customer booth link.
      assert.equal((await deliver()).status, 200);
      assert.equal(emails.length, 3); // Retry after insert does not repeat fulfillment mail.
    } finally { globalThis.fetch = oldFetch; db.close(); }
  });
}
