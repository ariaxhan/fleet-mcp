import { test } from 'node:test';
import assert from 'node:assert/strict';
import { onRequestPost } from '../functions/api/stripe/checkout.js';
import { VALID_ADDON_KEYS } from '../functions/lib/pricing.js';

// Exercise the handler with a local Stripe stub; no network or credentials.
test('event checkout bounds and deduplicates addons', async () => {
  const originalFetch = globalThis.fetch;
  const calls = [];
  globalThis.fetch = async (_url, init) => {
    calls.push(new URLSearchParams(init.body));
    return Response.json({ url: 'https://checkout.example/session' });
  };
  const checkout = (addons) => onRequestPost({
    request: new Request('https://example.com/api/stripe/checkout', {
      method: 'POST',
      body: JSON.stringify({ type: 'event', plan: 'signature', addons }),
    }),
    env: { STRIPE_SECRET_KEY: 'test-only', STRIPE_WEBHOOK_SECRET: 'test-only' },
  });
  try {
    assert.equal((await checkout(['addon_extra_time', 'addon_extra_time'])).status, 200);
    const duplicate = calls.at(-1);
    assert.equal(duplicate.get('metadata[gallery_hrs]'), '1056');
    assert.equal(duplicate.get('line_items[1][price_data][unit_amount]'), '2000');
    assert.equal(duplicate.has('line_items[2][quantity]'), false);

    assert.equal((await checkout([...VALID_ADDON_KEYS])).status, 200);
    assert.equal(calls.at(-1).get('line_items[3][quantity]'), '1');
    assert.equal((await checkout([])).status, 200);
    assert.equal(calls.at(-1).get('metadata[gallery_hrs]'), '720');

    const before = calls.length;
    assert.equal((await checkout(['unknown'])).status, 400);
    assert.equal((await checkout(Array(VALID_ADDON_KEYS.size + 1).fill('addon_extra_time'))).status, 400);
    assert.equal(calls.length, before, 'invalid selections must not call Stripe');
  } finally {
    globalThis.fetch = originalFetch;
  }
});
