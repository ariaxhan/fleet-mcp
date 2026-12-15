import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createHmac, webcrypto } from 'node:crypto';
import { sendEmail } from '../../functions/lib/email.js';
import { onRequestPost } from '../../functions/api/stripe/webhook.js';
import { onRequestGet as media } from '../../functions/media/orders/[file].js';

globalThis.crypto ||= webcrypto;

test('provider and transport errors never expose recipient in logs or results', async () => {
  const originalFetch = globalThis.fetch;
  const originalError = console.error;
  const logs = [];
  console.error = (...args) => logs.push(args);
  try {
    for (const status of [400, 422, 429, 500]) {
      globalThis.fetch = async () => new Response('bad recipient private@example.com', { status });
      assert.deepEqual(await sendEmail({ RESEND_API_KEY: 'fake' }, { to: 'private@example.com' }),
        { error: `HTTP ${status}`, status });
    }
    globalThis.fetch = async () => { throw new Error('private@example.com'); };
    assert.deepEqual(await sendEmail({ RESEND_API_KEY: 'fake' }, { to: 'private@example.com' }),
      { error: 'email transport failed', status: 0 });
    assert.ok(!JSON.stringify(logs).includes('private@example.com'));
  } finally { globalThis.fetch = originalFetch; console.error = originalError; }
});

test('SVG is denied before storage access; raster media is sandboxed', async () => {
  const denied = await media({ params: { file: 'aabbccddeeff0011-logo.svg' }, env: {} });
  assert.equal(denied.status, 404);
  const served = await media({ params: { file: 'aabbccddeeff0011-logo.png' }, env: {
    MEDIA: { get: async () => ({ body: 'image', httpEtag: 'test', writeHttpMetadata() {} }) },
  } });
  assert.match(served.headers.get('content-security-policy'), /sandbox/);
  assert.equal(served.headers.get('x-content-type-options'), 'nosniff');
});

test('failed paid-order delivery persists across retries and clears on success', async () => {
  const originalFetch = globalThis.fetch;
  const row = { customer_email: 'buyer@example.com', link_emailed_at: null };
  let processed = false;
  let failWrites = false;
  let sends = 0;
  const env = {
    STRIPE_SECRET_KEY: 'fake', STRIPE_WEBHOOK_SECRET: 'test-secret', RESEND_API_KEY: 'fake',
    DB: { prepare(sql) { return { bind(...args) { return {
      async first() { return sql.includes('stripe_processed_events') ? (processed ? {} : null) : row; },
      async run() {
        if (sql.includes('SET link_email_failed_at')) {
          if (failWrites) throw new Error('storage unavailable');
          row.link_email_failed_at = 'persisted'; row.link_email_failure_status = args[0];
        }
        if (sql.includes('SET link_emailed_at')) {
          row.link_emailed_at = 'sent'; row.link_email_failed_at = null; row.link_email_failure_status = null;
        }
        if (sql.includes('INSERT OR IGNORE INTO stripe_processed_events')) processed = true;
        return { meta: { changes: 0 } };
      },
    }; } }; } },
  };
  const invoke = () => {
    const body = JSON.stringify({ id: 'evt_local', type: 'checkout.session.completed', data: { object: {
      id: 'cs_local', payment_status: 'paid', metadata: { purchase_type: 'event', slug: 'local-test' },
    } } });
    const t = Math.floor(Date.now() / 1000);
    const sig = createHmac('sha256', env.STRIPE_WEBHOOK_SECRET).update(`${t}.${body}`).digest('hex');
    return onRequestPost({ env, request: new Request('https://local.test/api/stripe/webhook', {
      method: 'POST', body, headers: { 'Stripe-Signature': `t=${t},v1=${sig}` },
    }) });
  };
  try {
    globalThis.fetch = async () => { sends++; return new Response('rejected buyer@example.com', { status: 422 }); };
    assert.equal((await invoke()).status, 500);
    assert.equal(row.link_email_failure_status, 422);
    assert.equal(row.link_email_failed_at, 'persisted');
    assert.equal(processed, false);
    failWrites = true;
    assert.equal((await invoke()).status, 500);
    failWrites = false;
    globalThis.fetch = async () => { sends++; return Response.json({ id: 'sent' }); };
    assert.equal((await invoke()).status, 200);
    assert.equal(row.link_email_failed_at, null);
    assert.equal(row.link_email_failure_status, null);
    assert.equal(processed, true);
    await invoke();
    assert.equal(sends, 3);
  } finally { globalThis.fetch = originalFetch; }
});

test('admin billing exposes paid undeliverable orders for recovery', async () => {
  const { onRequestGet } = await import('../../functions/api/admin/billing.js');
  const res = await onRequestGet({
    data: { user: { email: 'admin@example.com' } },
    env: { ADMIN_EMAILS: 'admin@example.com', DB: { prepare(sql) { return {
      async all() { return { results: sql.includes('FROM events') ? [{
        slug: 'failed-order', paid: 1, link_emailed_at: null,
        link_email_failed_at: '2026-12-15', link_email_failure_status: 422,
      }] : [] }; },
    }; } } },
  });
  assert.equal(res.status, 200);
  const { orders } = await res.json();
  assert.equal(orders[0].paid_undeliverable, true);
  assert.equal(orders[0].link_email_failure_status, 422);
});
