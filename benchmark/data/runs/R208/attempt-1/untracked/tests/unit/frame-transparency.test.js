import { test } from 'node:test';
import assert from 'node:assert/strict';
import { deflateSync } from 'node:zlib';
import { validateFrameTransparency } from '../../functions/lib/png.js';
import { SLOTS } from '../../functions/lib/frame-spec.js';
import { onRequestPost } from '../../functions/api/admin/venue-frames.js';

function chunk(type, data) {
  const body = Buffer.concat([Buffer.from(type), data]);
  let crc = 0xffffffff;
  for (const byte of body) {
    crc ^= byte;
    for (let b = 0; b < 8; b++) crc = (crc >>> 1) ^ ((crc & 1) ? 0xedb88320 : 0);
  }
  const out = Buffer.alloc(data.length + 12);
  out.writeUInt32BE(data.length);
  body.copy(out, 4);
  out.writeUInt32BE((crc ^ 0xffffffff) >>> 0, out.length - 4);
  return out;
}
function png({ filter = 0, opaque = false, pixel, encoding = 6, excess = false } = {}) {
  const stride = 1080 * 4;
  const raw = Buffer.alloc((stride + 1) * 1920 + (excess ? 1 : 0));
  let previous = Buffer.alloc(stride);
  for (let y = 0; y < 1920; y++) {
    const row = Buffer.alloc(stride);
    for (let x = 0; x < 1080; x++) {
      row[x * 4] = (x * 7 + y * 13) & 255;
      row[x * 4 + 1] = (x + y * 3) & 255;
      row[x * 4 + 3] = opaque ? 255 : 0;
    }
    if (pixel && y === pixel.y) row[pixel.x * 4 + 3] = 1;
    const start = y * (stride + 1);
    raw[start] = filter;
    for (let i = 0; i < stride; i++) {
      const a = i >= 4 ? row[i - 4] : 0, b = previous[i], c = i >= 4 ? previous[i - 4] : 0;
      const p = a + b - c;
      const pa = Math.abs(p - a), pb = Math.abs(p - b), pc = Math.abs(p - c);
      const pred = [0, a, b, Math.floor((a + b) / 2), pa <= pb && pa <= pc ? a : pb <= pc ? b : c][filter] || 0;
      raw[start + 1 + i] = row[i] - pred;
    }
    previous = row;
  }
  const ihdr = Buffer.alloc(13);
  ihdr.writeUInt32BE(1080); ihdr.writeUInt32BE(1920, 4);
  ihdr[8] = 8; ihdr[9] = encoding;
  const compressed = deflateSync(raw);
  const mid = Math.floor(compressed.length / 2);
  return Buffer.concat([Buffer.from([137,80,78,71,13,10,26,10]), chunk('IHDR', ihdr),
    chunk('IDAT', compressed.subarray(0, mid)), chunk('IDAT', compressed.subarray(mid)), chunk('IEND', Buffer.alloc(0))]);
}

test('all PNG scanline filters and every layout accept transparent windows', async () => {
  for (let filter = 0; filter <= 4; filter++) {
    const bytes = png({ filter });
    for (const slots of Object.values(SLOTS)) assert.equal(await validateFrameTransparency(bytes, slots), null);
  }
});
test('rejects opaque and single nonzero alpha pixels, including slot edges', async () => {
  assert.match(await validateFrameTransparency(png({ opaque: true }), SLOTS.grid), /transparent/);
  for (const slots of Object.values(SLOTS)) {
    for (const s of slots) {
      assert.match(await validateFrameTransparency(png({ pixel: { x: s.x, y: s.y + 16 } }), slots), /transparent/);
    }
  }
  // Artwork outside the photo path remains valid (rounded corner included).
  assert.equal(await validateFrameTransparency(png({ pixel: { x: 60, y: 160 } }), SLOTS.grid), null);
});
test('fails closed on malformed, unsupported, and oversized decoded PNGs', async () => {
  const valid = png();
  const badCrc = Buffer.from(valid); badCrc[40] ^= 1;
  for (const bytes of [valid.subarray(0, -1), badCrc, png({ encoding: 2 }), png({ filter: 5 }), png({ excess: true })]) {
    assert.ok(await validateFrameTransparency(bytes, SLOTS.grid));
  }
});
test('direct multipart POST rejects before writes; valid upload persists', async () => {
  for (const opaque of [true, false]) {
    const writes = [];
    const form = new FormData();
    for (const [k, v] of Object.entries({ venue: 'demo', id: 'test', name: 'Test', layout: 'grid' })) form.set(k, v);
    form.set('bg', new Blob([png({ opaque })], { type: 'image/png' }), 'frame.png');
    const context = {
      request: new Request('https://local.test/api/admin/venue-frames', { method: 'POST', body: form }),
      data: { user: { email: 'admin@example.test' } },
      env: { ADMIN_EMAILS: 'admin@example.test',
        MEDIA: { put: async () => writes.push('r2') },
        DB: { prepare: () => ({ bind() { return this; }, first: async () => ({ id: 'owner' }), run: async () => writes.push('db') }) } },
    };
    const response = await onRequestPost(context);
    assert.equal(response.status, opaque ? 400 : 201);
    assert.deepEqual(writes, opaque ? [] : ['r2', 'db']);
  }
});
