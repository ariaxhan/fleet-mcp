// Run locally without services: node --test tests/admin-csrf.node.js
import test from 'node:test';
import assert from 'node:assert/strict';
import { onRequest } from '../functions/api/admin/_middleware.js';

const origin = 'https://admin.example.test';

for (const method of ['POST', 'PUT', 'PATCH', 'DELETE']) {
  for (const suppliedOrigin of [undefined, 'null', 'https://foreign.test',
    'https://sibling.example.test', 'http://admin.example.test',
    'https://admin.example.test:8443', `${origin}.foreign.test`]) {
    test(`${method} rejects origin ${suppliedOrigin}`, async () => {
      let called = false;
      const response = await onRequest({
        request: new Request(`${origin}/api/admin/delete?id=abc12345`, {
          method,
          headers: suppliedOrigin === undefined ? {} : { Origin: suppliedOrigin },
        }),
        next: () => { called = true; throw new Error('handler must not run'); },
      });
      assert.equal(response.status, 403);
      assert.equal(called, false);
      assert.deepEqual(await response.json(), { error: 'forbidden' });
    });
  }
  test(`${method} allows same-origin writes through to endpoint authorization`, async () => {
    const expected = new Response('endpoint response', { status: 401 });
    const response = await onRequest({
      request: new Request(`${origin}/api/admin/kill`, { method, headers: { Origin: origin } }),
      next: () => expected,
    });
    assert.equal(response, expected);
  });
}

for (const method of ['GET', 'HEAD', 'OPTIONS']) {
  test(`${method} remains available without Origin`, async () => {
    const expected = new Response(null, { status: 204 });
    assert.equal(await onRequest({
      request: new Request(`${origin}/api/admin/me`, { method }),
      next: () => expected,
    }), expected);
  });
}
