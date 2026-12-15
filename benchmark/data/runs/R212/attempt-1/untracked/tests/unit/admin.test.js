import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readdir } from 'node:fs/promises';
import { adminJson, requireAdmin } from '../../functions/lib/admin.js';
import { onRequestPost as start } from '../../functions/api/admin/start.js';

const user = { email: 'admin@example.com' };
const env = { ADMIN_EMAILS: user.email };

test('admin JSON has a boolean outcome and preserves payload, status and headers', async () => {
  for (const [body, status, ok] of [
    [{ event: { status: 'active' } }, 200, true],
    [{ slug: 'test' }, 201, true],
    [{ error: 'invalid' }, 400, false],
    [{ ok: true, error: 'failed' }, 500, false],
    [{ ok: false, failed: ['key'] }, 207, false],
    [{ ok: false, failed: ['key'] }, 200, false],
  ]) {
    const response = adminJson(body, { status, headers: { 'X-Test': 'kept' } });
    assert.equal(response.status, status);
    assert.match(response.headers.get('content-type'), /application\/json/);
    assert.equal(response.headers.get('X-Test'), 'kept');
    assert.deepEqual(await response.json(), { ...body, ok });
  }
});

test('requireAdmin keeps its gate contract and emits consistent denial bodies', async () => {
  for (const [data, status, error] of [
    [{}, 401, 'unauthorized'],
    [{ user: { email: 'other@example.com' } }, 403, 'forbidden'],
  ]) {
    const gate = requireAdmin({ data, env });
    assert.equal(gate.error.status, status);
    assert.deepEqual(await gate.error.json(), { error, ok: false });
  }
  assert.deepEqual(requireAdmin({ data: { user }, env }), { user });
});

test('every admin handler returns JSON with ok:false when unauthenticated', async () => {
  const directory = new URL('../../functions/api/admin/', import.meta.url);
  for (const file of await readdir(directory)) {
    if (!file.endsWith('.js')) continue;
    const handlers = await import(new URL(file, directory));
    for (const [name, handler] of Object.entries(handlers)) {
      if (!/^onRequest(Get|Post|Delete|Patch)$/.test(name)) continue;
      const response = await handler({
        data: {}, env: {},
        request: new Request('https://local.invalid/api/admin/' + file.slice(0, -3)),
      });
      assert.equal(response.status, 401, `${file} ${name}`);
      const body = await response.json();
      assert.equal(body.ok, false, `${file} ${name}`);
    }
  }
});

test('start success includes ok:true and retains the event payload', async () => {
  const event = { event_id: 'test-event', status: 'active' };
  let reads = 0;
  const DB = {
    prepare() {
      return {
        bind() { return this; },
        async first() {
          return reads++ === 0 ? { ...event, status: 'pending', duration_hrs: 72 } : event;
        },
        async run() {},
      };
    },
  };
  const response = await start({
    data: { user }, env: { ...env, DB },
    request: new Request('https://local.invalid/api/admin/start', {
      method: 'POST', body: JSON.stringify({ event_id: event.event_id }),
    }),
  });
  assert.equal(response.status, 200);
  assert.deepEqual(await response.json(), { event, ok: true });
});
