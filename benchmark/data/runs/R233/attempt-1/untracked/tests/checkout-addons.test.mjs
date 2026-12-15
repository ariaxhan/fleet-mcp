import { test } from 'node:test';
import assert from 'node:assert/strict';
import { onRequestPost } from '../functions/api/stripe/checkout.js';
import { VALID_ADDON_KEYS } from '../functions/lib/pricing.js';

test('event checkout bounds and deduplicates addons before charging', async (t) => {
  const calls = [];
  t.mock.method(globalThis, 'fetch', async (_url, init) => {
    calls.push(new URLSearchParams(init.body));
    return Response.json({ url: 'https://checkout.example/session' });
  });
  const checkout = (addons) => onRequestPost({
    request: new Request('https://our4cuts.example/api/stripe/checkout', {
      method: 'POST',
      body: JSON.stringify({ type: 'event', plan: 'signature', addons }),
    }),
    env: { STRIPE_SECRET_KEY: 'test-only', STRIPE_WEBHOOK_SECRET: 'test-only' },
  });

  const duplicate = await checkout(['addon_extra_time', 'addon_extra_time']);
  assert.equal(duplicate.status, 200);
  assert.equal(calls[0].get('metadata[gallery_hrs]'), '1056');
  assert.equal(calls[0].get('line_items[1][price_data][unit_amount]'), '2000');
  assert.equal(calls[0].get('line_items[2][quantity]'), null);

  const all = await checkout([...VALID_ADDON_KEYS]);
  assert.equal(all.status, 200);
  assert.equal(calls[1].get('line_items[3][quantity]'), '1');
  assert.equal(calls[1].get('line_items[4][quantity]'), null);

  for (const length of [VALID_ADDON_KEYS.size + 1, 24, 101]) {
    const oversized = await checkout(Array(length).fill('addon_extra_time'));
    assert.equal(oversized.status, 400);
    assert.deepEqual(await oversized.json(), { error: 'too many addons' });
  }
  const unknown = await checkout(['unknown']);
  assert.equal(unknown.status, 400);
  assert.equal(calls.length, 2);
});
