import assert from 'node:assert/strict';
import { test } from 'node:test';
import { onRequest } from '../../functions/api/admin/_middleware.js';

const origin = 'https://our4cuts.com';

function run(method, suppliedOrigin, path = '/api/admin/delete?id=abc12345') {
  let calls = 0;
  const headers = suppliedOrigin === undefined ? {} : { Origin: suppliedOrigin };
  const result = onRequest({
    request: new Request(origin + path, { method, headers }),
    // An authenticated admin still needs to satisfy the Origin check.
    data: { user: { email: 'admin@example.com' } },
    next: () => { calls++; return new Response('handler'); },
  });
  return { result, calls };
}

test('admin mutations reject untrusted or missing origins before dispatch', () => {
  for (const method of ['POST', 'DELETE', 'PUT', 'PATCH']) {
    for (const suppliedOrigin of [
      undefined, 'null', 'https://other.example',
      'https://booth.our4cuts.com', 'http://our4cuts.com',
      'https://our4cuts.com:8443', 'https://our4cuts.com.other.example',
    ]) {
      const { result, calls } = run(method, suppliedOrigin);
      assert.equal(result.status, 403, `${method}: ${suppliedOrigin}`);
      assert.equal(calls, 0);
    }
  }
});

test('same-origin mutations continue to the existing authorization and handler', () => {
  for (const method of ['POST', 'DELETE', 'PUT', 'PATCH']) {
    for (const path of ['/api/admin/delete', '/api/admin/hide', '/api/admin/kill', '/api/admin/clients']) {
      const { result, calls } = run(method, origin, path);
      assert.equal(result.status, 200);
      assert.equal(calls, 1);
    }
  }
});

test('read-only and preflight requests do not require an origin', () => {
  for (const method of ['GET', 'HEAD', 'OPTIONS']) {
    const { calls } = run(method);
    assert.equal(calls, 1);
  }
});

test('same-origin checks work for local development and preview hosts', () => {
  for (const url of ['http://localhost:8788', 'https://preview.our4cuts.pages.dev']) {
    let calls = 0;
    onRequest({
      request: new Request(`${url}/api/admin/hide`, { method: 'POST', headers: { Origin: url } }),
      next: () => { calls++; },
    });
    assert.equal(calls, 1);
  }
});
