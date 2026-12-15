import { test } from 'node:test';
import assert from 'node:assert/strict';
import { deflateSync } from 'node:zlib';
import { onRequestPost } from '../../functions/api/admin/venue-frames.js';
import { SLOTS, CANVAS_W, CANVAS_H } from '../../functions/lib/frame-spec.js';

function chunk(type, data) {
  const body = Buffer.concat([Buffer.from(type), data]);
  let crc = 0xffffffff;
  for (const byte of body) {
    crc ^= byte;
    for (let i = 0; i < 8; i++) crc = (crc >>> 1) ^ ((crc & 1) ? 0xedb88320 : 0);
  }
  const head = Buffer.alloc(4), tail = Buffer.alloc(4);
  head.writeUInt32BE(data.length); tail.writeUInt32BE((crc ^ 0xffffffff) >>> 0);
  return Buffer.concat([head, body, tail]);
}
function png(layout, filter, opaque = false) {
  const stride = CANVAS_W * 4;
  const raw = Buffer.alloc((stride + 1) * CANVAS_H);
  let previous = Buffer.alloc(stride);
  for (let y = 0; y < CANVAS_H; y++) {
    const row = Buffer.alloc(stride, 120);
    for (let x = 0; x < CANVAS_W; x++) {
      row[x * 4 + 3] = !opaque && SLOTS[layout].some(s => x >= s.x && x < s.x + s.w && y >= s.y && y < s.y + s.h) ? 0 : 255;
    }
    const offset = y * (stride + 1);
    raw[offset] = filter;
    for (let i = 0; i < stride; i++) {
      const a = i >= 4 ? row[i - 4] : 0, b = previous[i], c = i >= 4 ? previous[i - 4] : 0;
      const p = a + b - c;
      const paeth = Math.abs(p-a) <= Math.abs(p-b) && Math.abs(p-a) <= Math.abs(p-c) ? a : Math.abs(p-b) <= Math.abs(p-c) ? b : c;
      const predictor = [0, a, b, (a+b) >>> 1, paeth][filter];
      raw[offset + 1 + i] = (row[i] - predictor) & 255;
    }
    previous = row;
  }
  const ihdr = Buffer.alloc(13);
  ihdr.writeUInt32BE(CANVAS_W); ihdr.writeUInt32BE(CANVAS_H, 4); ihdr[8] = 8; ihdr[9] = 6;
  return Buffer.concat([Buffer.from([137,80,78,71,13,10,26,10]), chunk('IHDR', ihdr), chunk('IDAT', deflateSync(raw)), chunk('IEND', Buffer.alloc(0))]);
}
async function upload(bytes, layout) {
  let writes = 0;
  const form = new FormData();
  for (const [key, value] of Object.entries({venue: 'demo', id: 'test', name: 'Test', layout})) form.set(key, value);
  form.set('bg', new Blob([bytes]), 'frame.png');
  const response = await onRequestPost({
    request: new Request('https://example.com/api/admin/venue-frames', { method: 'POST', body: form }),
    data: { user: { email: 'admin@example.com' } },
    env: {
      ADMIN_EMAILS: 'admin@example.com', MEDIA: { put: async () => { writes++; } },
      DB: { prepare: () => ({ bind() { return this; }, first: async () => ({ id: 'owner' }), run: async () => { writes++; } }) },
    },
  });
  return { status: response.status, writes, body: await response.json() };
}

test('direct opaque POST fails before any storage writes', async () => {
  const result = await upload(png('grid', 0, true), 'grid');
  assert.equal(result.status, 400); assert.equal(result.writes, 0);
});
for (let filter = 0; filter <= 4; filter++) {
  const layout = Object.keys(SLOTS)[filter % 4];
  test(`punched ${layout}, PNG filter ${filter}, succeeds`, async () => {
    const result = await upload(png(layout, filter), layout);
    assert.equal(result.status, 201, JSON.stringify(result.body)); assert.equal(result.writes, 2);
  });
}
test('different layout and truncated PNG fail without writes', async () => {
  const bytes = png('grid', 4);
  for (const [image, layout] of [[bytes, 'hero'], [bytes.subarray(0, bytes.length - 8), 'grid']]) {
    const result = await upload(image, layout);
    assert.equal(result.status, 400); assert.equal(result.writes, 0);
  }
});
