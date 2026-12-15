import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { onRequestGet as booth } from '../../functions/v/[slug]/index.js';
import { onRequestGet as board } from '../../functions/v/[slug]/board.js';

function context(event, venue) {
  return {
    params: { slug: 'party' },
    request: new Request('https://our4cuts.com/v/party/'),
    env: {
      DB: { prepare(sql) { return { bind() { return { async first() {
        const liveVenue = venue && venue.soft_deleted_at == null ? venue : null;
        if (sql.includes('UNION ALL')) {
          return liveVenue ? { ...liveVenue, is_event: 0 } : event ? { ...event, is_event: 1, public_board: 1 } : null;
        }
        if (sql.includes('FROM venues')) return liveVenue;
        // Model the query's deletion filter so a regression to hiding rows fails.
        return sql.includes('soft_deleted_at IS NULL') && event?.soft_deleted_at != null ? null : event;
      } }; } }; } },
      ASSETS: { async fetch() { return new Response('<html><head></head><body>Live template</body></html>'); } },
    },
  };
}

for (const lang of ['en', 'ko']) {
  const copy = JSON.parse(await readFile(new URL(`../../public/v/i18n/${lang}.json`, import.meta.url)));
  for (const finalized of [false, true]) {
    test(`${lang}: ${finalized ? 'finalized' : 'expired'} event lifecycle`, async () => {
      const ctx = context({ status: 'expired', default_lang: lang, soft_deleted_at: finalized ? '2026-06-08' : null });
      for (const route of finalized ? [booth, board] : [booth]) {
        const response = await route(ctx);
        assert.equal(response.status, 410);
        assert.match(response.headers.get('content-type'), /text\/html/);
        assert.equal(response.headers.get('cache-control'), 'no-store');
        assert.equal(response.headers.get('x-robots-tag'), 'noindex');
        const html = await response.text();
        assert.ok(html.includes(`<html lang="${lang}">`));
        for (const key of ['heading', 'body', 'home']) assert.ok(html.includes(copy[`event_ended.${key}`]));
        assert.ok(html.includes('href="https://our4cuts.com/"'));
      }
      if (!finalized) assert.equal((await board(ctx)).status, 200);
    });
  }
}

for (const route of [booth, board]) {
  test(`${route === booth ? 'booth' : 'board'}: missing, deleted venue, active and backend failures`, async () => {
    assert.equal((await route(context())).status, 404);
    assert.equal((await route(context(null, { soft_deleted_at: '2026-06-08', public_board: 1 }))).status, 404);
    assert.equal((await route(context({ status: 'active', soft_deleted_at: null }))).status, 200);
    const ctx = context();
    delete ctx.env.DB;
    assert.equal((await route(ctx)).status, 503);
    ctx.env.DB = { prepare() { throw new Error('DB offline'); } };
    assert.equal((await route(ctx)).status, 503);
  });
  test(`${route === booth ? 'booth' : 'board'}: active venue wins over retired event`, async () => {
    const ctx = context({ status: 'expired', soft_deleted_at: '2026-06-08' }, { public_board: 1 });
    assert.equal((await route(ctx)).status, 200);
    ctx.env.ASSETS.fetch = async () => new Response('', { status: 503 });
    assert.equal((await route(ctx)).status, 503);
  });
}
test('plain venue does not expose its retired event board', async () => {
  assert.equal((await board(context({ soft_deleted_at: '2026-06-08' }, { public_board: 0 }))).status, 404);
});
