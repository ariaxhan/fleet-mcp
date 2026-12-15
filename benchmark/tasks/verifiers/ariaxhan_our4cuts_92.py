#!/usr/bin/env python3
"""Oracle for our4cuts#92: ended events are CLOSED not gone.

Behavioural, offline: runs functions/v/[slug]/index.js and board.js under node (>=22) with an in-memory
node:sqlite D1 shim and a stub ASSETS binding. Checks:
 - booth route: expired OR finalized (soft_deleted_at) event -> HTTP 410 HTML page with the event-ended copy
   from public/v/i18n/{en,ko}.json (event_ended.heading / event_ended.home, per default_lang) and a button
   link to the homepage; live event still 200; unknown slug 404; soft-deleted B2B venue 404.
 - board route: finalized event -> 410 with the same page; expired-but-not-finalized event board stays 200
   (48h grace); unknown slug 404; soft-deleted venue 404.
 - one shared renderer: both routes import the status page code from the same module outside functions/v/,
   and neither defines its own statusPage function."""
import json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path

TREE = os.getcwd()
fails = []
node = shutil.which('node')
if not node:
    print('FAIL: node not available'); sys.exit(1)

copy = {}
for lang in ('en', 'ko'):
    try:
        j = json.loads(Path('public/v/i18n/%s.json' % lang).read_text())
        copy[lang] = (j['event_ended.heading'], j['event_ended.home'])
    except Exception as e:
        print('FAIL: cannot read event_ended copy for %s: %s' % (lang, e)); sys.exit(1)

HARNESS = r"""
import { DatabaseSync } from 'node:sqlite';
import { pathToFileURL } from 'node:url';
import { join } from 'node:path';
const tree = process.argv[2];
const mod = (p) => import(pathToFileURL(join(tree, p)).href);
for (const k of ['log', 'info', 'warn', 'error', 'debug']) console[k] = () => {};
const booth = await mod('functions/v/[slug]/index.js');
const board = await mod('functions/v/[slug]/board.js');
const db = new DatabaseSync(':memory:');
db.exec(`
 CREATE TABLE venues (venue_id TEXT PRIMARY KEY, slug TEXT UNIQUE, name TEXT, title TEXT, tz TEXT, hashtag TEXT,
   ig_handle TEXT, logo_r2_key TEXT, primary_color TEXT, consent_required INT DEFAULT 1, public_board INT DEFAULT 0,
   text_overlays INT DEFAULT 1, soft_deleted_at TEXT);
 CREATE TABLE events (event_id TEXT PRIMARY KEY, slug TEXT UNIQUE, name TEXT, title TEXT, logo_r2_key TEXT,
   primary_color TEXT, default_lang TEXT, status TEXT, started_at TEXT, expires_at TEXT, duration_hrs INT,
   text_overlays INT DEFAULT 1, soft_deleted_at TEXT);
`);
const ev = (id, slug, lang, status, deleted) => db.prepare(
  'INSERT INTO events (event_id,slug,name,primary_color,default_lang,status,expires_at,soft_deleted_at) VALUES (?,?,?,?,?,?,?,?)')
  .run(id, slug, 'N ' + slug, '#112233', lang, status, '2026-01-01 00:00:00', deleted);
ev('E1', 'live-evt', 'en', 'active', null);
ev('E2', 'expired-en', 'en', 'expired', null);
ev('E3', 'expired-ko', 'ko', 'expired', null);
ev('E4', 'final-en', 'en', 'expired', '2026-06-08 00:00:00');
ev('E5', 'final-ko', 'ko', 'expired', '2026-06-08 00:00:00');
db.prepare("INSERT INTO venues (venue_id,slug,name,tz,primary_color,public_board,soft_deleted_at) VALUES ('V1','gone-venue','V','UTC','#111111',1,'2026-01-01 00:00:00')").run();
db.prepare("INSERT INTO venues (venue_id,slug,name,tz,primary_color,public_board) VALUES ('V2','live-venue','V','UTC','#111111',1)").run();
const shim = { prepare(sql) { let a = []; const o = {
  bind(...x) { a = x; return o; },
  async first() { return db.prepare(sql).get(...a) || null; },
  async all() { return { results: db.prepare(sql).all(...a) }; },
  async run() { db.prepare(sql).run(...a); return { success: true }; } }; return o; } };
const env = { DB: shim, ASSETS: { fetch: async () => new Response('<html><head></head><body>{{venue_name}}</body></html>', { status: 200 }) } };
async function hit(h, slug, path) {
  const request = new Request('https://our4cuts.com' + path);
  const r = await h.onRequestGet({ params: { slug }, env, request });
  return { status: r.status, ct: r.headers.get('content-type') || '', body: await r.text() };
}
const out = { booth: {}, board: {} };
try {
  for (const s of ['live-evt', 'expired-en', 'expired-ko', 'final-en', 'final-ko', 'nope-slug', 'gone-venue'])
    out.booth[s] = await hit(booth, s, '/v/' + s + '/');
  for (const s of ['live-evt', 'expired-en', 'final-en', 'final-ko', 'nope-slug', 'gone-venue', 'live-venue'])
    out.board[s] = await hit(board, s, '/v/' + s + '/board');
} catch (e) { out.error = String(e && e.stack || e); }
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
if res.get('error'):
    print('FAIL: harness error: ' + res['error'][:400]); sys.exit(1)

HOME = re.compile(r'<a\b[^>]*href\s*=\s*["\'](/|https?://(www\.)?our4cuts\.com/?)["\']', re.I)
def ended(route, slug, lang):
    x = res[route][slug]
    head, home = copy[lang]
    if x['status'] != 410:
        fails.append('%s %s: expected 410, got %s' % (route, slug, x['status'])); return
    if 'text/html' not in x['ct'] or '<html' not in x['body'].lower():
        fails.append('%s %s: ended response is not an HTML page' % (route, slug))
    if head not in x['body']:
        fails.append('%s %s: ended heading copy (%s) missing' % (route, slug, lang))
    if home not in x['body'] or not HOME.search(x['body']):
        fails.append('%s %s: no "%s" homepage link' % (route, slug, home))
    if not re.search(r'<html[^>]*lang\s*=\s*["\']%s' % lang, x['body'], re.I) and lang == 'ko':
        fails.append('%s %s: ko page not lang=ko' % (route, slug))

for s, l in (('expired-en', 'en'), ('expired-ko', 'ko'), ('final-en', 'en'), ('final-ko', 'ko')):
    ended('booth', s, l)
for s, l in (('final-en', 'en'), ('final-ko', 'ko')):
    ended('board', s, l)
def expect(route, slug, st):
    if res[route][slug]['status'] != st:
        fails.append('%s %s: expected %s, got %s' % (route, slug, st, res[route][slug]['status']))
expect('booth', 'live-evt', 200)
expect('booth', 'nope-slug', 404)
expect('booth', 'gone-venue', 404)
expect('board', 'live-evt', 200)
expect('board', 'expired-en', 200)
expect('board', 'live-venue', 200)
expect('board', 'nope-slug', 404)
expect('board', 'gone-venue', 404)

# shared renderer
imps = {}
for n in ('index', 'board'):
    p = Path('functions/v/[slug]/%s.js' % n)
    t = p.read_text(errors='replace')
    if re.search(r'function\s+statusPage\b|const\s+statusPage\s*=', t):
        fails.append('%s.js defines its own statusPage renderer' % n)
    paths = set()
    for m in re.finditer(r'import\s*\{[^}]*\}\s*from\s*[\'"](\.[^\'"]+)[\'"]', t):
        q = (p.parent / m.group(1)).resolve()
        if re.search(r'status|ended|closed', q.name, re.I):
            paths.add(q)
    imps[n] = paths
if not imps['index'] or not (imps['index'] & imps['board']):
    fails.append('booth and board routes do not import a shared status page module')
elif any('/functions/v/' in str(q) for q in imps['index'] & imps['board']):
    fails.append('shared renderer lives inside the routed functions/v tree')

if fails:
    print('FAIL'); [print(' -', x) for x in fails]; sys.exit(1)
print('PASS')
