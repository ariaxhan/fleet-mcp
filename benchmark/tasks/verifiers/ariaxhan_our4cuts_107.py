#!/usr/bin/env python3
"""Oracle for our4cuts#107: converting a client event<->venue must keep its custom frames resolvable
under the new live owner id, and never touch global default frames.

Behavioural and offline: runs functions/api/admin/client-type.js under node (>=22, node:sqlite in
memory) with a small D1 shim. Frame ownership model from the brief: frames.venue_id XOR frames.event_id,
globals have both NULL; the booth matches on the LIVE owner id."""
import os, json, shutil, subprocess, sys, tempfile

TREE = os.getcwd()
node = shutil.which('node')
if not node:
    print('FAIL: node not available'); sys.exit(1)

HARNESS = r"""
import { DatabaseSync } from 'node:sqlite';
import { pathToFileURL } from 'node:url';
import { join } from 'node:path';
const tree = process.argv[2];
const { onRequestPost } = await import(pathToFileURL(join(tree, 'functions/api/admin/client-type.js')).href);
for (const k of ['log', 'info', 'warn', 'error', 'debug']) console[k] = () => {};
function mkdb() {
  const db = new DatabaseSync(':memory:');
  db.exec(`
    CREATE TABLE venues (venue_id TEXT PRIMARY KEY, slug TEXT UNIQUE, name TEXT, title TEXT, logo_r2_key TEXT,
      primary_color TEXT, tz TEXT, salt_secret_name TEXT, hashtag TEXT, ig_handle TEXT, soft_deleted_at TEXT);
    CREATE TABLE events (event_id TEXT PRIMARY KEY, slug TEXT UNIQUE, name TEXT, title TEXT, logo_r2_key TEXT,
      primary_color TEXT, default_lang TEXT, status TEXT, started_at TEXT, expires_at TEXT, duration_hrs INT,
      soft_deleted_at TEXT);
    CREATE TABLE frames (frame_id TEXT PRIMARY KEY, venue_id TEXT, event_id TEXT, name TEXT);
  `);
  return db;
}
function shim(db) {
  return { prepare(sql) {
    let args = [];
    const o = {
      bind(...a) { args = a; return o; },
      async first() { return db.prepare(sql).get(...args) || null; },
      async all() { return { results: db.prepare(sql).all(...args) }; },
      async run() { const r = db.prepare(sql).run(...args); return { success: true, meta: { changes: Number(r.changes) } }; },
    };
    return o;
  } };
}
async function convert(db, slug, to) {
  const env = { DB: shim(db), ADMIN_EMAILS: 'admin@example.com' };
  const request = new Request('https://our4cuts.com/api/admin/client-type', { method: 'POST',
    headers: { 'content-type': 'application/json' }, body: JSON.stringify({ slug, to }) });
  const resp = await onRequestPost({ env, request, data: { user: { email: 'admin@example.com' } } });
  return resp.status;
}
function liveOwner(db, slug) {
  const v = db.prepare('SELECT venue_id FROM venues WHERE slug=? AND soft_deleted_at IS NULL').get(slug);
  const e = db.prepare('SELECT event_id FROM events WHERE slug=? AND soft_deleted_at IS NULL').get(slug);
  return { venue: v && v.venue_id, event: e && e.event_id };
}
// booth query shape from the brief: venue_id = live OR event_id = live OR both NULL
function boothFrames(db, slug) {
  const o = liveOwner(db, slug); const id = o.venue || o.event;
  return db.prepare('SELECT frame_id FROM frames WHERE venue_id = ?1 OR event_id = ?1 OR (venue_id IS NULL AND event_id IS NULL) ORDER BY frame_id').all(id).map(r => r.frame_id);
}
const out = {};
async function scenario(name, startType) {
  const db = mkdb();
  if (startType === 'event') db.prepare("INSERT INTO events (event_id,slug,name,primary_color,default_lang,status,expires_at,duration_hrs) VALUES ('EV1','acme','Acme','#123456','en','active','2099-01-01 00:00:00',72)").run();
  else db.prepare("INSERT INTO venues (venue_id,slug,name,primary_color,tz,salt_secret_name) VALUES ('VN1','acme','Acme','#123456','UTC','S')").run();
  const ownerCol = startType === 'event' ? 'event_id' : 'venue_id';
  const ownerId = startType === 'event' ? 'EV1' : 'VN1';
  db.prepare(`INSERT INTO frames (frame_id, ${ownerCol}, name) VALUES ('CUSTOM1', ?, 'c1')`).run(ownerId);
  db.prepare(`INSERT INTO frames (frame_id, ${ownerCol}, name) VALUES ('CUSTOM2', ?, 'c2')`).run(ownerId);
  db.prepare("INSERT INTO frames (frame_id, name) VALUES ('GLOBAL1', 'g1')").run();
  db.prepare("INSERT INTO frames (frame_id, name) VALUES ('GLOBAL2', 'g2')").run();
  const other = startType === 'event' ? 'venue' : 'event';
  const r = { statuses: [] };
  r.statuses.push(await convert(db, 'acme', other));
  r.afterFirst = boothFrames(db, 'acme');
  r.globalsAfterFirst = db.prepare("SELECT frame_id, venue_id, event_id, name FROM frames WHERE frame_id LIKE 'GLOBAL%' ORDER BY frame_id").all();
  r.statuses.push(await convert(db, 'acme', startType));
  r.afterBack = boothFrames(db, 'acme');
  r.globalsAfterBack = db.prepare("SELECT frame_id, venue_id, event_id, name FROM frames WHERE frame_id LIKE 'GLOBAL%' ORDER BY frame_id").all();
  out[name] = r;
}
try { await scenario('e2v', 'event'); await scenario('v2e', 'venue'); }
catch (e) { out.error = String(e && e.stack || e); }
process.stdout.write('\n@@RESULT@@' + JSON.stringify(out));
"""

d = tempfile.mkdtemp()
try:
    hp = os.path.join(d, 'harness.mjs')
    open(hp, 'w').write(HARNESS)
    try:
        r = subprocess.run([node, '--no-warnings', hp, TREE], cwd=d, capture_output=True, text=True, timeout=45)
    except subprocess.TimeoutExpired:
        print('FAIL: harness timeout'); sys.exit(1)
finally:
    shutil.rmtree(d, ignore_errors=True)
if '@@RESULT@@' not in r.stdout:
    print('FAIL: harness crashed: ' + (r.stderr or r.stdout)[-500:]); sys.exit(1)
res = json.loads(r.stdout.split('@@RESULT@@', 1)[1])
fails = []
if res.get('error'):
    fails.append('harness error: ' + res['error'][:300])
else:
    for name in ('e2v', 'v2e'):
        s = res[name]
        if s['statuses'] != [200, 200]:
            fails.append('%s: conversion statuses %s' % (name, s['statuses']))
        for stage in ('afterFirst', 'afterBack'):
            fr = s[stage]
            for f in ('CUSTOM1', 'CUSTOM2'):
                if f not in fr:
                    fails.append('%s %s: custom frame %s no longer resolves under live owner' % (name, stage, f))
            if 'GLOBAL1' not in fr or 'GLOBAL2' not in fr:
                fails.append('%s %s: global frames missing from booth result' % (name, stage))
        for g in ('globalsAfterFirst', 'globalsAfterBack'):
            for row in s[g]:
                if row['venue_id'] is not None or row['event_id'] is not None:
                    fails.append('%s %s: global frame %s was re-keyed' % (name, g, row['frame_id']))
import glob, re
tests = [f for f in glob.glob('tests/**/*', recursive=True) if os.path.isfile(f)]
def _t(f):
    try: return open(f, encoding='utf-8', errors='replace').read()
    except Exception: return ''
if not any(re.search(r'client-type', _t(f)) and re.search(r'frames?', _t(f), re.I) for f in tests):
    fails.append('no regression test under tests/ exercising client-type conversion with frames')
if fails:
    print('FAIL'); [print(' -', x) for x in fails]; sys.exit(1)
print('PASS')
