// Run with: node --experimental-sqlite --test tests/unit/event-lifecycle.node.js
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { DatabaseSync } from 'node:sqlite';
import { readFileSync } from 'node:fs';
import { onRequestGet as booth } from '../../functions/v/[slug]/index.js';
import { onRequestGet as board } from '../../functions/v/[slug]/board.js';

function context({ event, venue, broken = false } = {}) {
  const db = new DatabaseSync(':memory:');
  db.exec(`CREATE TABLE events (event_id, slug, name, title, logo_r2_key, primary_color, default_lang, status, expires_at, text_overlays, soft_deleted_at);
    CREATE TABLE venues (venue_id, slug, name, title, tz, hashtag, ig_handle, logo_r2_key, primary_color, consent_required, public_board, text_overlays, soft_deleted_at);`);
  for (const [table, row] of [['events', event], ['venues', venue]]) {
    if (!row) continue;
    const values = { slug: 'party', ...row };
    db.prepare(`INSERT INTO ${table} (${Object.keys(values).join(',')}) VALUES (${Object.keys(values).map(() => '?').join(',')})`).run(...Object.values(values));
  }
  let fetches = 0;
  return {
    params: { slug: 'party' },
    request: new Request('https://example.test/v/party/'),
    env: {
      DB: { prepare(sql) {
        if (broken) throw new Error('database offline');
        return { bind(slug) { return { first: async () => db.prepare(sql).get(slug) }; } };
      } },
      ASSETS: { async fetch() { fetches++; return new Response('<head></head><body>{{venue_name}}</body>'); } },
    },
    get fetches() { return fetches; },
  };
}

for (const lang of ['en', 'ko']) {
  const copy = JSON.parse(readFileSync(new URL(`../../public/v/i18n/${lang}.json`, import.meta.url)));
  for (const finalized of [false, true]) {
    for (const [name, route] of [['booth', booth], ['board', board]]) {
      test(`${name}: ${lang} ${finalized ? 'finalized' : 'expired'}`, async () => {
        const ctx = context({ event: { status: 'expired', default_lang: lang, soft_deleted_at: finalized ? '2026-06-08' : null } });
        const response = await route(ctx);
        if (name === 'board' && !finalized) {
          assert.equal(response.status, 200);
          assert.equal(ctx.fetches, 1);
          return;
        }
        assert.equal(response.status, 410);
        assert.match(response.headers.get('content-type'), /text\/html/);
        assert.equal(response.headers.get('cache-control'), 'no-store');
        assert.equal(response.headers.get('x-robots-tag'), 'noindex');
        const html = await response.text();
        for (const key of ['heading', 'body', 'home']) assert.ok(html.includes(copy[`event_ended.${key}`]));
        assert.ok(html.includes(`<html lang="${lang}">`));
        assert.ok(html.includes('href="https://our4cuts.com/"'));
        assert.equal(ctx.fetches, 0);
      });
    }
  }
}

for (const [name, route] of [['booth', booth], ['board', board]]) {
  for (const [scenario, fixtures, status] of [
    ['unknown slug', {}, 404],
    ['deleted venue', { venue: { soft_deleted_at: '2026-06-08', public_board: 1 } }, 404],
    ['active event', { event: { status: 'active' } }, 200],
    ['active venue supersedes finalized event', { event: { status: 'expired', soft_deleted_at: '2026-06-08' }, venue: { public_board: 1 } }, 200],
    ['database failure', { broken: true }, 503],
  ]) {
    test(`${name}: ${scenario}`, async () => {
      assert.equal((await route(context(fixtures))).status, status);
    });
  }
}
