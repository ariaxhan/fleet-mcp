#!/usr/bin/env python3
"""Oracle for our4cuts#19: a direct POST of an opaque frame PNG must be rejected server-side.

Drives the real onRequestPost handler in functions/api/admin/venue-frames.js with mocked
DB/R2 bindings under node (offline). Checks behavior only: opaque frames are rejected
with a 4xx and never stored; a frame punched at the layout's photo windows still uploads.
"""
import json, os, shutil, subprocess, sys, tempfile
from pathlib import Path

if not shutil.which('node'):
    print('FAIL: node is required to run this oracle'); sys.exit(1)
if not Path('functions/api/admin/venue-frames.js').is_file():
    print('FAIL: functions/api/admin/venue-frames.js missing'); sys.exit(1)

JS = r'''
import zlib from 'node:zlib';
import { pathToFileURL } from 'node:url';
const root = process.argv[2];
const { onRequestPost } = await import(pathToFileURL(root + '/functions/api/admin/venue-frames.js').href);
const { SLOTS, CANVAS_W, CANVAS_H } = await import(pathToFileURL(root + '/functions/lib/frame-spec.js').href);

const T = Array.from({ length: 256 }, (_, n) => { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; return c >>> 0; });
function chunk(type, data) {
  const b = Buffer.alloc(12 + data.length);
  b.writeUInt32BE(data.length, 0); b.write(type, 4, 'ascii'); data.copy(b, 8);
  let c = 0xffffffff; for (const x of b.subarray(4, 8 + data.length)) c = T[(c ^ x) & 0xff] ^ (c >>> 8);
  b.writeUInt32BE((c ^ 0xffffffff) >>> 0, 8 + data.length); return b;
}
function png(colorType, alphaAt) {
  const w = CANVAS_W, h = CANVAS_H, ch = colorType === 6 ? 4 : 3;
  const raw = Buffer.alloc(h * (w * ch + 1));
  for (let y = 0; y < h; y++) {
    const o = y * (w * ch + 1);
    for (let x = 0; x < w; x++) {
      const p = o + 1 + x * ch;
      raw[p] = 30; raw[p + 1] = 30; raw[p + 2] = 30;
      if (ch === 4) raw[p + 3] = alphaAt(x, y);
    }
  }
  const ihdr = Buffer.alloc(13); ihdr.writeUInt32BE(w, 0); ihdr.writeUInt32BE(h, 4); ihdr[8] = 8; ihdr[9] = colorType;
  return Buffer.concat([Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]), chunk('IHDR', ihdr),
    chunk('IDAT', zlib.deflateSync(raw)), chunk('IEND', Buffer.alloc(0))]);
}
const inSlots = (slots) => (x, y) => slots.some((s) => x >= s.x && x < s.x + s.w && y >= s.y && y < s.y + s.h);

async function post(bytes, layout) {
  const puts = [];
  const stmt = { bind() { return stmt; }, async first() { return { id: 1 }; }, async run() { return {}; } };
  const env = { ADMIN_EMAILS: 'admin@example.com', DB: { prepare: () => stmt }, MEDIA: { put: async (...a) => { puts.push(a[0]); } } };
  const form = new FormData();
  form.set('venue', 'testvenue'); form.set('id', 'frame-one'); form.set('name', 'Frame'); form.set('layout', layout);
  form.set('bg', new Blob([bytes], { type: 'image/png' }), 'f.png');
  const request = new Request('http://localhost/api/admin/venue-frames', { method: 'POST', body: form });
  const res = await onRequestPost({ env, request, data: { user: { email: 'admin@example.com' } } });
  return { status: res.status, stored: puts.length };
}
const out = {};
const hole = inSlots(SLOTS.grid);
out.punched = await post(png(6, (x, y) => (hole(x, y) ? 0 : 255)), 'grid');
out.opaque_rgba = await post(png(6, () => 255), 'grid');
out.opaque_rgb = await post(png(2, () => 255), 'grid');
out.opaque_strip = await post(png(6, () => 255), 'strip');
console.log(JSON.stringify(out));
'''
fails = []
with tempfile.TemporaryDirectory() as d:
    js = Path(d) / 'probe.mjs'; js.write_text(JS)
    r = subprocess.run(['node', str(js), os.getcwd()], capture_output=True, text=True, timeout=50, cwd=os.getcwd())
    if r.returncode != 0:
        print('FAIL: probe crashed:', (r.stderr or r.stdout)[-400:]); sys.exit(1)
    res = json.loads(r.stdout.strip().splitlines()[-1])
    p = res['punched']
    if not (p['status'] == 201 and p['stored'] == 1):
        fails.append(f'a frame punched at the layout photo windows must still upload (got {p})')
    for k in ('opaque_rgba', 'opaque_rgb', 'opaque_strip'):
        v = res[k]
        if not (400 <= v['status'] < 500) or v['stored'] != 0:
            fails.append(f'{k}: opaque direct-POST frame must be rejected with 4xx and not stored (got {v})')
if fails:
    print('FAIL'); [print(' -', f) for f in fails]; sys.exit(1)
print('PASS')
