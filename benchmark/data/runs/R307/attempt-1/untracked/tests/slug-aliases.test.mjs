import assert from 'node:assert/strict';
import test from 'node:test';
import { onRequestGet as booth } from '../functions/v/[slug]/index.js';
import { onRequestGet as board } from '../functions/v/[slug]/board.js';

for (const [name, handler, suffix] of [['booth', booth, ''], ['board', board, '/board']]) {
  for (const trailing of ['', '/']) {
    test(`${name} alias preserves suffix, slash and query (${trailing || 'no slash'})`, async () => {
      const response = await handler({
        params: { slug: 'worldcup' },
        env: {}, // Redirect must work before any DB or asset lookup.
        request: new Request(`https://example.com/v/worldcup${suffix}${trailing}?lang=ko&source=qr`),
      });
      assert.equal(response.status, 301);
      assert.equal(response.headers.get('location'), `https://example.com/v/soccer${suffix}${trailing}?lang=ko&source=qr`);
    });
  }

  for (const slug of ['soccer', 'unknown']) {
    test(`${name} ${slug} follows normal lookup without redirecting`, async () => {
      const response = await handler({
        params: { slug },
        env: { DB: { prepare: () => ({ bind: () => ({ first: async () => null }) }) } },
        request: new Request(`https://example.com/v/${slug}${suffix}`),
      });
      assert.equal(response.status, 404);
      assert.equal(response.headers.get('location'), null);
    });
  }
}
