import { test } from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { onRequestPost } from '../functions/api/admin/client-type.js';
import { onRequestGet } from '../functions/api/frames.js';

// Execute the handlers' actual SQL against SQLite, with the D1 statement interface.
function database(path) {
  const query = (sql, args = []) => JSON.parse(execFileSync('python3', ['-c', `
import json, sqlite3, sys
with sqlite3.connect(sys.argv[1]) as db:
    db.row_factory = sqlite3.Row
    cursor = db.execute(sys.argv[2], json.loads(sys.argv[3]))
    print(json.dumps([dict(row) for row in cursor.fetchall()]))
`, path, sql, JSON.stringify(args)], { encoding: 'utf8' }));
  return {
    prepare(sql) {
      let args = [];
      const statement = {
        bind(...values) { args = values; return statement; },
        async first() { return query(sql, args)[0] ?? null; },
        async all() { return { results: query(sql, args) }; },
        async run() { query(sql, args); },
      };
      return statement;
    },
  };
}

for (const initialType of ['event', 'venue']) {
  test(`custom frames survive ${initialType} conversion and round trips`, async () => {
    const dir = mkdtempSync(join(tmpdir(), 'client-frames-'));
    try {
      const DB = database(join(dir, 'test.sqlite'));
      for (const sql of [
        `CREATE TABLE venues (venue_id TEXT PRIMARY KEY, slug TEXT, name TEXT, title TEXT, logo_r2_key TEXT, primary_color TEXT, soft_deleted_at TEXT, tz TEXT, salt_secret_name TEXT, hashtag TEXT, ig_handle TEXT)`,
        `CREATE TABLE events (event_id TEXT PRIMARY KEY, slug TEXT, name TEXT, title TEXT, logo_r2_key TEXT, primary_color TEXT, soft_deleted_at TEXT, expires_at TEXT, default_lang TEXT, status TEXT, started_at TEXT, duration_hrs INTEGER)`,
        `CREATE TABLE frames (frame_id TEXT PRIMARY KEY, venue_id TEXT, event_id TEXT, active INTEGER, name_en TEXT, name_ko TEXT, png_r2_key TEXT, spec_json TEXT)`,
        `INSERT INTO ${initialType}s (${initialType}_id, slug, name) VALUES ('source-id', 'client', 'Client')`,
        `INSERT INTO frames VALUES ('custom', ${initialType === 'venue' ? "'source-id', NULL" : "NULL, 'source-id'"}, 1, 'Custom', NULL, 'custom.png', '{}')`,
        `INSERT INTO frames VALUES ('global', NULL, NULL, 1, 'Global', NULL, '/global.png', '{}')`,
        `INSERT INTO frames VALUES ('other', 'other-owner', NULL, 1, 'Other', NULL, 'other.png', '{}')`,
      ]) await DB.prepare(sql).run();
      const env = { DB, ADMIN_EMAILS: 'admin@example.com' };
      const unchanged = (await DB.prepare("SELECT * FROM frames WHERE frame_id != 'custom' ORDER BY frame_id").all()).results;
      const frames = async (slug) => (await (await onRequestGet({ env, request: new Request(`https://local/api/frames?venue=${slug}`) })).json()).frames.map(f => f.id);
      assert.deepEqual(await frames('client'), ['custom']);
      const otherType = initialType === 'event' ? 'venue' : 'event';
      for (const to of [otherType, initialType, otherType]) {
        const response = await onRequestPost({ env, data: { user: { email: 'admin@example.com' } }, request: new Request('https://local/api/admin/client-type', {
          method: 'POST', body: JSON.stringify({ slug: 'client', to }),
        }) });
        assert.equal(response.status, 200);
        assert.deepEqual(await frames('client'), ['custom']);
        const owner = await DB.prepare(`SELECT ${to}_id AS id FROM ${to}s WHERE slug = 'client'`).first();
        const frame = await DB.prepare("SELECT * FROM frames WHERE frame_id = 'custom'").first();
        assert.equal(frame[`${to}_id`], owner.id);
        assert.equal(frame[`${to === 'event' ? 'venue' : 'event'}_id`], null);
        assert.deepEqual((await DB.prepare("SELECT * FROM frames WHERE frame_id != 'custom' ORDER BY frame_id").all()).results, unchanged);
        assert.deepEqual(await frames('unknown'), ['global']);
      }
    } finally { rmSync(dir, { recursive: true, force: true }); }
  });
}
