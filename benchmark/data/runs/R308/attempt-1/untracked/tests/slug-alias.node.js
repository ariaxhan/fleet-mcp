// Run with: node --test tests/slug-alias.node.js
import test from 'node:test';
import assert from 'node:assert/strict';
import { onRequestGet as booth } from '../functions/v/[slug]/index.js';
import { onRequestGet as board } from '../functions/v/[slug]/board.js';

for (const [name, handler, suffix] of [['booth', booth, ''], ['board', board, '/board']]) {
  for (const trailing of ['', '/']) {
    test(`${name} alias redirects permanently, preserving suffix and query (${trailing || 'no slash'})`, async () => {
      const response = await handler({
        params: { slug: 'worldcup' },
        request: new Request(`https://example.com/v/worldcup${suffix}${trailing}?lang=ko&ref=qr%2Fprint`),
        // Redirects must work before any backend or asset access.
        env: new Proxy({}, { get() { throw new Error('Unexpected backend access'); } }),
      });
      assert.equal(response.status, 301);
      assert.equal(response.headers.get('location'),
        `https://example.com/v/soccer${suffix}${trailing}?lang=ko&ref=qr%2Fprint`);
    });
  }

  for (const slug of ['soccer', 'unknown', 'constructor']) {
    test(`${name} ${slug} follows normal lookup without redirecting`, async () => {
      const queries = [];
      const response = await handler({
        params: { slug },
        request: new Request(`https://example.com/v/${slug}${suffix}`),
        env: { DB: { prepare() { return { bind(value) {
          queries.push(value);
          return { first: async () => null };
        } }; } } },
      });
      assert.equal(response.status, 404);
      assert.equal(response.headers.get('location'), null);
      assert.ok(queries.length > 0);
      assert.ok(queries.every(value => value === slug));
    });
  }
}

test('canonical board still enforces public_board visibility', async () => {
  const response = await board({
    params: { slug: 'soccer' },
    request: new Request('https://example.com/v/soccer/board'),
    env: { DB: { prepare() { return { bind() {
      return { first: async () => ({ public_board: 0 }) };
    } }; } } },
  });
  assert.equal(response.status, 404);
});
