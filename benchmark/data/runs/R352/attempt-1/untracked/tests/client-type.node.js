// Run with: node --test tests/client-type.node.js (Node 22+).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { DatabaseSync } from 'node:sqlite';
import { onRequestPost } from '../functions/api/admin/client-type.js';
import { onRequestGet } from '../functions/api/frames.js';

// Execute the handlers' SQL in SQLite rather than matching SQL strings in a mock.
function d1(sqlite) {
  return {
    prepare(sql) {
      const statement = sqlite.prepare(sql);
      let args = [];
      // D1 accepts numbered ?1 parameters; node:sqlite binds these by name.
      const params = () => /\?\d/.test(sql)
        ? [Object.fromEntries(args.map((value, i) => [String(i + 1), value]))]
        : args;
      return {
        bind(...values) { args = values; return this; },
        async first() { return statement.get(...params()) ?? null; },
        async all() { return { results: statement.all(...params()) }; },
        async run() { return statement.run(...params()); },
      };
    },
  };
}

for (const initialType of ['event', 'venue']) {
  test(`${initialType} custom frames survive new and reactivated owner conversions`, async () => {
    const sqlite = new DatabaseSync(':memory:');
    try {
      sqlite.exec(`
        CREATE TABLE venues (venue_id TEXT PRIMARY KEY, slug TEXT UNIQUE, name TEXT,
          title TEXT, logo_r2_key TEXT, primary_color TEXT, soft_deleted_at TEXT,
          tz TEXT, salt_secret_name TEXT, hashtag TEXT, ig_handle TEXT);
        CREATE TABLE events (event_id TEXT PRIMARY KEY, slug TEXT UNIQUE, name TEXT,
          title TEXT, logo_r2_key TEXT, primary_color TEXT, soft_deleted_at TEXT,
          expires_at TEXT, default_lang TEXT, status TEXT, started_at TEXT, duration_hrs INTEGER);
        CREATE TABLE frames (frame_id TEXT PRIMARY KEY, venue_id TEXT REFERENCES venues(venue_id),
          event_id TEXT REFERENCES events(event_id), name_en TEXT, name_ko TEXT,
          png_r2_key TEXT, spec_json TEXT, active INTEGER);
        INSERT INTO ${initialType}s (${initialType}_id, slug, name) VALUES ('source', 'client', 'Client');
        INSERT INTO ${initialType}s (${initialType}_id, slug, name) VALUES ('other', 'other', 'Other');
        INSERT INTO frames VALUES ('custom', ${initialType === 'venue' ? "'source', NULL" : "NULL, 'source'"},
          'Custom', 'Custom', 'uploads/custom.png', '{}', 1);
        INSERT INTO frames VALUES ('inactive', ${initialType === 'venue' ? "'source', NULL" : "NULL, 'source'"},
          'Inactive', 'Inactive', 'uploads/inactive.png', '{}', 0);
        INSERT INTO frames VALUES ('unrelated', ${initialType === 'venue' ? "'other', NULL" : "NULL, 'other'"},
          'Other', 'Other', 'uploads/other.png', '{}', 1);
        INSERT INTO frames VALUES ('global', NULL, NULL, 'Global', 'Global', '/global.png', '{}', 1);
      `);
      const env = { DB: d1(sqlite), ADMIN_EMAILS: 'admin@example.com' };
      const untouched = sqlite.prepare("SELECT * FROM frames WHERE frame_id IN ('global', 'unrelated') ORDER BY frame_id").all();
      const frames = async (slug) => {
        const response = await onRequestGet({ env, request: new Request(`https://example.com/api/frames?venue=${slug}`) });
        assert.equal(response.status, 200);
        return (await response.json()).frames.map(frame => frame.id);
      };
      assert.deepEqual(await frames('client'), ['custom']);
      const opposite = initialType === 'event' ? 'venue' : 'event';
      for (const to of [opposite, initialType, opposite]) {
        const response = await onRequestPost({ env, data: { user: { email: 'admin@example.com' } },
          request: new Request('https://example.com/api/admin/client-type', {
            method: 'POST', body: JSON.stringify({ slug: 'client', to }),
          }),
        });
        assert.equal(response.status, 200);
        assert.deepEqual(await frames('client'), ['custom']);
        const owner = sqlite.prepare(`SELECT ${to}_id AS id FROM ${to}s WHERE slug = 'client'`).get();
        for (const frame of sqlite.prepare("SELECT * FROM frames WHERE frame_id IN ('custom', 'inactive')").all()) {
          assert.equal(frame[`${to}_id`], owner.id);
          assert.equal(frame[`${to === 'event' ? 'venue' : 'event'}_id`], null);
        }
        assert.deepEqual(sqlite.prepare("SELECT * FROM frames WHERE frame_id IN ('global', 'unrelated') ORDER BY frame_id").all(), untouched);
        assert.deepEqual(await frames('unknown'), ['global']);
      }
    } finally { sqlite.close(); }
  });
}
