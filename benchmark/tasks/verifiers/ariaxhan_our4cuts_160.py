#!/usr/bin/env python3
"""Oracle for our4cuts#160: the booth must not offer the board link / QR board slug for events whose
public_board is off. The server contract (functions/v/[slug]/index.js) injects window.__VENUE__ with
public_board === false for board-private events and true otherwise.

The three booth gates (landing #board-link reveal, result-screen window.__boardHref__, QR slug
window.__shareVenue__) are located in public/v/assets/booth-v.js, their guard expressions are
evaluated under node against venue objects, and the landing link must still default to hidden in
public/v/_shell.html. Offline; requires node.
"""
import json, re, shutil, subprocess, sys

fails = []
node = shutil.which('node')
if not node:
    print('FAIL: node not available'); sys.exit(1)
src = open('public/v/assets/booth-v.js', encoding='utf-8').read()
shell = open('public/v/_shell.html', encoding='utf-8').read()

m_href = re.search(r'window\.__boardHref__\s*=\s*([^;]+);', src)
m_qr = re.search(r'window\.__shareVenue__\s*=\s*([^;]+);', src)
m_link = re.search(r'if\s*\(\s*boardLink\s*&&\s*(.+?)\)\s*\{', src)
if not (m_href and m_qr and m_link):
    print('FAIL: could not locate board gates', bool(m_href), bool(m_qr), bool(m_link)); sys.exit(1)

H = r"""
const cases = {
  private: {is_event: true, slug: 'soccer2', public_board: false},
  public:  {is_event: true, slug: 'prom', public_board: true},
  venue:   {is_event: false, slug: 'demo', public_board: false},
};
const exprs = JSON.parse(process.argv[process.argv.length-1]);
const out = {};
for (const [k, v] of Object.entries(cases)) {
  const venue = () => v; const boardLink = {};
  out[k] = {};
  for (const [name, e] of Object.entries(exprs)) {
    try { out[k][name] = new Function('v', 'venue', 'boardLink', 'return (' + e + ');')(v, venue, boardLink); }
    catch (err) { out[k][name] = 'ERR ' + err; }
  }
}
console.log(JSON.stringify(out));
"""
exprs = {'href': m_href.group(1), 'qr': m_qr.group(1), 'link': m_link.group(1)}
r = subprocess.run([node, '-e', H, json.dumps(exprs)], capture_output=True, text=True, timeout=30)
if r.returncode != 0:
    print('FAIL: node error', r.stderr[:500]); sys.exit(1)
o = json.loads(r.stdout)
for k in ('private', 'venue'):
    if o[k]['href']: fails.append('%s: result-screen board href still set: %r' % (k, o[k]['href']))
    if o[k]['qr']: fails.append('%s: QR board slug still set: %r' % (k, o[k]['qr']))
    if o[k]['link']: fails.append('%s: landing See-board link still revealed' % k)
if not (isinstance(o['public']['href'], str) and o['public']['href'].endswith('/v/prom/board')):
    fails.append('public event lost its board href: %r' % (o['public']['href'],))
if o['public']['qr'] != 'prom':
    fails.append('public event lost its QR board slug: %r' % (o['public']['qr'],))
if not o['public']['link']:
    fails.append('public event lost its landing See-board link')
if not re.search(r'<a[^>]*id="board-link"[^>]*\bhidden\b', shell):
    fails.append('#board-link no longer hidden by default in _shell.html')
if fails:
    print('FAILURES:'); [print(' - ' + f) for f in fails]; sys.exit(1)
print('PASS')
