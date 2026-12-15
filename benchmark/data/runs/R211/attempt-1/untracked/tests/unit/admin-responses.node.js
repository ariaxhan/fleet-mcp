import { test } from 'node:test';
import assert from 'node:assert/strict';
import { requireAdmin } from '../../functions/lib/admin.js';
import { onRequestPost as hide } from '../../functions/api/admin/hide.js';
import { onRequestPost as remove } from '../../functions/api/admin/delete.js';
import { onRequestPost as move } from '../../functions/api/admin/move.js';
import { onRequestGet as recap, onRequestPost as sendRecap } from '../../functions/api/admin/recap.js';

const env = { ADMIN_EMAILS: 'admin@example.com', MEDIA: {} };
const admin = { email: 'admin@example.com' };
const context = (user, query = '') => ({
  env, data: { user }, request: new Request('https://example.com/api/admin/action' + query),
});

for (const [name, handler] of Object.entries({ hide, remove, move, recap, sendRecap })) {
  for (const [user, status, error] of [
    [null, 401, 'unauthorized'],
    [{ email: 'other@example.com' }, 403, 'forbidden'],
  ]) {
    test(`${name}: ${status} is a JSON error before accessing storage`, async () => {
      const response = await handler(context(user));
      assert.equal(response.status, status);
      assert.match(response.headers.get('content-type'), /application\/json/);
      assert.deepEqual(await response.json(), { error });
      if (!name.toLowerCase().includes('recap')) {
        assert.equal(response.headers.get('access-control-allow-origin'), '*');
      }
    });
  }
  test(`${name}: invalid input returns a readable JSON error`, async () => {
    const response = await handler(context(admin));
    assert.ok(response.status >= 400);
    const body = await response.json();
    assert.equal(typeof body.error, 'string');
    assert.ok(body.error.length);
  });
}

test('requireAdmin preserves the authorized user and fails closed with no allowlist', async () => {
  assert.equal(requireAdmin(context(admin)).user, admin);
  const response = requireAdmin({ env: {}, data: { user: admin } }).error;
  assert.equal(response.status, 403);
  assert.deepEqual(await response.json(), { error: 'forbidden' });
});

// Exercise the browser helper without booting the DOM-driven panel.
const { readFileSync } = await import('node:fs');
const { runInNewContext } = await import('node:vm');
const source = readFileSync(new URL('../../public/admin-page/admin.js', import.meta.url), 'utf8');
const helper = source.match(/  async function responseError\(res\) \{[\s\S]*?\n  \}/)[0];
const responseError = runInNewContext(`(${helper.trim()})`);
for (const [body, expected] of [
  ['{"error":"forbidden"}', 'forbidden'],
  ['write failed', 'write failed'],
  ['<html>edge failure</html>', 'Request failed (HTTP 502)'],
  ['', 'Request failed (HTTP 502)'],
  ['{}', 'Request failed (HTTP 502)'],
]) {
  test(`client surfaces error for ${JSON.stringify(body)} without consuming response`, async () => {
    const response = new Response(body, { status: 502 });
    assert.equal(await responseError(response), expected);
    assert.equal(await response.text(), body);
  });
}
