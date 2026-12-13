// Suite: Render (PRD 4.8). Fixture browser: identity, dedup, isolation, cancel, deadlines, quota, data-loss labeling.
import { runSuite } from './lib';
import { fixture } from './render-fixture';
import { RENDER_PRINCIPAL_LIMIT, RENDER_DAILY_LIMIT } from '../../src/render';

const state = async (f: any, a: any) => (await f.call('/jobs/' + a.body.render_id)).body;

await runSuite('render', '1', async r => {
  await r.check('queue/enqueue-returns-202-and-job-completes-later', async () => {
    const f = await fixture(); const a = await f.call('/enqueue', { idempotency_key: 'render-first' });
    const queued = (await state(f, a)).state; f.finish(); await f.hub.alarm();
    return [a.status, queued, (await state(f, a)).state, (await state(f, a)).context_closed];
  }, [202, 'queued', 'complete', true]);
  await r.check('idempotency/replay-and-conflict', async () => {
    const f = await fixture();
    await f.call('/enqueue', { idempotency_key: 'render-first', delay_ms: 2000 });
    const replay = await f.call('/enqueue', { idempotency_key: 'render-first', delay_ms: 2000 });
    const conflict = await f.call('/enqueue', { idempotency_key: 'render-first', delay_ms: 1 });
    return [replay.body.replayed, conflict.status];
  }, [true, 409]);
  await r.check('browser/reused-across-jobs-contexts-isolated', async () => {
    const f = await fixture(); f.finish();
    const a = await f.call('/enqueue', { idempotency_key: 'reuse-aaaa' }); await f.hub.alarm();
    const b = await f.call('/enqueue', { idempotency_key: 'reuse-bbbb' }); await f.hub.alarm();
    const [ja, jb] = [await state(f, a), await state(f, b)];
    return [f.counts().launches, ja.context_id !== jb.context_id, ja.session_id === jb.session_id, jb.initial_cookie_count, jb.reused];
  }, [1, true, true, 0, true]);
  await r.check('dedup/same-page-hit-changed-page-miss', async () => {
    const f = await fixture(); f.finish();
    const a = await f.call('/enqueue', { idempotency_key: 'ident-aaaa' }); await f.hub.alarm();
    const b = await f.call('/enqueue', { idempotency_key: 'ident-bbbb' }); await f.hub.alarm();
    f.shot.bytes = [7];
    const c = await f.call('/enqueue', { idempotency_key: 'ident-cccc' }); await f.hub.alarm();
    const [ja, jb, jc] = [await state(f, a), await state(f, b), await state(f, c)];
    return [ja.cache_status, jb.cache_status, jb.stored_render_id === ja.id, jc.cache_status, jc.screenshot_hash !== ja.screenshot_hash, jc.render_identity_hash === ja.render_identity_hash];
  }, ['miss', 'hit', true, 'miss', true, true]);
  await r.check('identity/viewport-change-changes-identity', async () => {
    const f = await fixture(); f.finish();
    const a = await f.call('/enqueue', { idempotency_key: 'ident-aaaa' }); await f.hub.alarm();
    const d = await f.call('/enqueue', { idempotency_key: 'ident-dddd', viewport: { width: 500, height: 800 } }); await f.hub.alarm();
    return (await state(f, a)).render_identity_hash !== (await state(f, d)).render_identity_hash;
  }, true);
  for (const [id, input] of [['viewport-too-small', { viewport: { width: 5, height: 800 } }], ['unknown-state', { state: { theme: 'neon' } }], ['non-fixture-url', { url: 'https://excluded.invalid' }]] as const) {
    await r.check(`input/${id}-400`, async () => (await (await fixture()).call('/enqueue', { idempotency_key: `bad-${id}`, ...input })).status, 400);
  }
  await r.check('capacity/principal-limit-enforced', async () => {
    const f = await fixture();
    for (let i = 0; i < RENDER_PRINCIPAL_LIMIT; i++) await f.call('/enqueue', { idempotency_key: `capacity-${i}` });
    return (await f.call('/enqueue', { idempotency_key: 'capacity-more' })).body.error;
  }, 'render_principal_concurrency');
  await r.check('capacity/revoked-principal-queued-job-cancelled-no-launch', async () => {
    const f = await fixture(); const a = await f.call('/enqueue', { idempotency_key: 'revoke-aaaa' });
    f.db.prepare("UPDATE tokens SET revoked_at='2026-01-01' WHERE principal_id='publisher'").run();
    await f.hub.alarm();
    return [f.counts().launches, f.data.get('job:' + a.body.render_id).state];
  }, [0, 'cancelled']);
  await r.check('failure/context-closed-and-interrupted-run-is-data-loss', async () => {
    const f = await fixture(true); const a = await f.call('/enqueue', { idempotency_key: 'render-failure' });
    f.finish(); await f.hub.alarm();
    const j = await state(f, a);
    const job = f.data.get('job:' + a.body.render_id); job.state = 'running'; f.data.set('job:' + job.id, job);
    await f.hub.alarm();
    return [j.state, j.context_closed, f.data.get('job:' + job.id).error];
  }, ['failed', true, 'interrupted_data_loss']);
  for (const phase of ['launch', 'context', 'screenshot', 'r2', 'cleanup', 'browser-close']) {
    await r.check(`deadline/${phase}-bounded-and-queue-released`, async () => {
      const f = await fixture(false, phase); const a = await f.call('/enqueue', { idempotency_key: 'deadline-first' });
      f.finish(); const alarm = f.hub.alarm(); await f.hub.alarm(); await alarm;
      const first = await state(f, a);
      const b = await f.call('/enqueue', { idempotency_key: 'deadline-second' });
      return [first.state, ['render_deadline_exceeded', 'context_cleanup_failed', 'render_failed'].includes(first.error), !!first.completed_at, b.status];
    }, ['failed', true, true, 202]);
  }
  await r.check('cancel/queued-terminal-unknown', async () => {
    const f = await fixture(); const q = await f.call('/enqueue', { idempotency_key: 'cancel-queued' });
    const c1 = (await f.call('/cancel/' + q.body.render_id)).body.result;
    const c2 = (await f.call('/cancel/' + q.body.render_id)).body.result;
    const unknown = (await f.call('/cancel/' + crypto.randomUUID())).status;
    const done = await f.call('/enqueue', { idempotency_key: 'cancel-after' }); f.finish(); await f.hub.alarm();
    return [c1, c2, unknown, (await f.call('/cancel/' + done.body.render_id)).body.result, [...f.data.keys()].filter(k => k.startsWith('latest:')).length >= 1];
  }, ['cancelled', 'cancelled', 404, 'already_complete', true]);
  await r.check('isolation/principal-cannot-read-or-cancel-foreign-job', async () => {
    const f = await fixture(); f.finish();
    const a = await f.callAs('publisher', '/enqueue', { idempotency_key: 'pool-aaaa1' }); await f.hub.alarm();
    return [(await f.callAs('agent', '/jobs/' + a.body.render_id)).status, (await f.callAs('agent', '/cancel/' + a.body.render_id)).status];
  }, [404, 404]);
  await r.check('quota/daily-limit-and-usage-report', async () => {
    const f = await fixture(); f.finish();
    const a = await f.call('/enqueue', { idempotency_key: 'quota-aaaa' }); await f.hub.alarm();
    const u = (await f.call('/usage')).body;
    const key = [...f.data.keys()].find(k => k.startsWith('usage:'))!;
    f.data.set(key, { ...f.data.get(key), enqueued: RENDER_DAILY_LIMIT });
    const over = await f.call('/enqueue', { idempotency_key: 'quota-bbbb' });
    return [u.today.enqueued, u.today.complete, u.quota.daily_renders_remaining, over.body.error, typeof (await state(f, a)).est_cost_usd];
  }, [1, 1, RENDER_DAILY_LIMIT - 1, 'render_quota_exceeded', 'number']);
  r.pending('live/real-browser-rendering-on-production', 'The fixture suite uses a synthetic browser. Real Browser Rendering on production is evidenced by docs/gates/evidence/g2-render-prod-2026-12-13.png and scripts/platform-render-proof.mjs, not re-run here.');
});
