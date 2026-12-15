import { test } from 'node:test';
import assert from 'node:assert/strict';
import { sendEmail } from '../functions/lib/email.js';
import { onRequestGet } from '../functions/api/admin/billing.js';
import { onRequestGet as media } from '../functions/media/orders/[file].js';

test('provider and transport errors never expose recipient text in results or logs', async () => {
  const originalFetch = globalThis.fetch;
  const originalError = console.error;
  const logs = [];
  console.error = (...args) => logs.push(args);
  try {
    for (const status of [400, 422, 429, 500]) {
      globalThis.fetch = async () => new Response('invalid recipient private@example.com', { status });
      assert.deepEqual(await sendEmail({ RESEND_API_KEY: 'test' }, { to: 'private@example.com' }), {
        error: `HTTP ${status}`, status,
      });
    }
    globalThis.fetch = async () => { throw new Error('private@example.com'); };
    assert.deepEqual(await sendEmail({ RESEND_API_KEY: 'test' }, { to: 'private@example.com' }), {
      error: 'email transport failed', status: 0,
    });
    assert.ok(!JSON.stringify(logs).includes('private@example.com'));
  } finally {
    globalThis.fetch = originalFetch;
    console.error = originalError;
  }
});

test('billing keeps unresolved paid links visible regardless of order age or alert', async () => {
  const orders = [
    { slug: 'stuck', paid: 1, created_at: '2020-01-01', link_alert_sent_at: '2020-01-02' },
    { slug: 'recovered', paid: 1, link_emailed_at: '2020-01-03' },
    { slug: 'manual', paid: 0 },
  ];
  const response = await onRequestGet({
    data: { user: { email: 'admin@example.com' } },
    env: { ADMIN_EMAILS: 'admin@example.com', DB: { prepare: (sql) => ({
      all: async () => ({ results: sql.includes('FROM events') ? orders : [] }),
    }) } },
  });
  assert.equal(response.status, 200);
  const data = await response.json();
  assert.deepEqual(data.orders.map(o => o.link_delivery_status), ['undelivered', 'accepted', 'not_applicable']);
  assert.equal(data.orders[0].link_alert_sent_at, '2020-01-02');
});

test('legacy SVG order assets cannot be served', async () => {
  const response = await media({ params: { file: 'aabbccddeeff0011-logo.svg' }, env: {} });
  assert.equal(response.status, 404);
});
