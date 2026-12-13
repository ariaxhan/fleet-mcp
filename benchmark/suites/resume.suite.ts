// Suite: interruption and resume (PRD 4.7). Worker death, fenced stale writers, pinned versions, wait_id survival.
import { runSuite } from './lib';
import { setup } from '../../tests/harness';
import { recoverOutbox, OUTBOX_BACKOFF_BASE_S } from '../../src/core';
import { WaitHub } from '../../src/wait';

const SHA = 'b'.repeat(40);
const DOC = 'ariaxhan/fleet-mcp/AGENTS.md';
const doc = (body: string, key: string, base?: number) => ({ body, change_note: 'n', idempotency_key: key, expected_version: base,
  source: { repo: 'ariaxhan/fleet-mcp', commit: SHA, path: 'AGENTS.md' }, source_observed_at: new Date().toISOString() });
const start = (call: any, t: string, session: string, worker: string, key: string) =>
  call(t, '/v1/handoff/attempt', { session, task: 'fleet-mcp#bench', worker, idempotency_key: key });
const cp = (call: any, t: string, session: string, n: number, fence: number, state: unknown, key: string, pins?: unknown) =>
  call(t, '/v1/handoff/checkpoint', { session, attempt_id: `${session}#${n}`, fence, state, pins, idempotency_key: key });

await runSuite('resume', '1', async r => {
  await r.check('worker-death/successor-supersedes-and-zombie-write-rejected', async () => {
    const { tokens, call } = await setup(), t = tokens.agent;
    await start(call, t, 's1', 'w1', 'start-0001');
    await cp(call, t, 's1', 1, 1, { step: 'one' }, 'cp-00001');
    const a2 = await start(call, t, 's1', 'w2', 'start-0002');
    const zombie = await cp(call, t, 's1', 1, 1, { step: 'zombie' }, 'cp-00002');
    const ok = await cp(call, t, 's1', 2, 2, { step: 'two' }, 'cp-00003');
    return [a2.body.attempt_id, a2.body.fence, a2.body.superseded, zombie.status, zombie.body.error, ok.status];
  }, ['s1#2', 2, ['s1#1'], 409, 'stale_fence', 201]);
  await r.check('retry/start-and-checkpoint-are-idempotent', async () => {
    const { tokens, call } = await setup(), t = tokens.agent;
    await start(call, t, 's2', 'w1', 'start-0001');
    const again = await start(call, t, 's2', 'w1', 'start-0001');
    await cp(call, t, 's2', 1, 1, { step: 'x' }, 'cp-00001');
    const cp2 = await cp(call, t, 's2', 1, 1, { step: 'x' }, 'cp-00001');
    return [again.body.replayed, cp2.body.replayed === true || cp2.status === 200 || cp2.status === 201];
  }, [true, true]);
  await r.check('resume/reads-prior-checkpoint-not-repo-rebuild', async () => {
    const { tokens, call } = await setup(), t = tokens.agent;
    await start(call, t, 's3', 'w1', 'start-0001');
    await cp(call, t, 's3', 1, 1, { step: 'half-done', files: ['a.txt'] }, 'cp-00001');
    await start(call, t, 's3', 'w2', 'start-0002');
    const res = await call(t, '/v1/handoff/resume?session=s3');
    return [res.status, res.body.checkpoint?.state, res.body.prior_attempt ?? res.body.checkpoint?.attempt_id ? true : false];
  }, [200, { step: 'half-done', files: ['a.txt'] }, true]);
  await r.check('resume/no-checkpoint-is-labeled-partial', async () => {
    const { tokens, call } = await setup(), t = tokens.agent;
    await start(call, t, 's4', 'w1', 'start-0001');
    const res = await call(t, '/v1/handoff/resume?session=s4');
    return [res.body.partial, res.body.checkpoint];
  }, [true, null]);
  await r.check('resume/pinned-doc-change-flagged-never-substituted', async () => {
    const { tokens, call } = await setup(), t = tokens.agent;
    await call(t, '/v1/docs/publish', doc('one', 'key-rs0001'));
    await start(call, t, 's5', 'w1', 'start-0001');
    await cp(call, t, 's5', 1, 1, {}, 'cp-00001', { docs: { [DOC]: 1 } });
    await call(t, '/v1/docs/publish', doc('two', 'key-rs0002', 1));
    const res = await call(t, '/v1/handoff/resume?session=s5');
    const pin = res.body.composition.docs.pinned[0];
    return [pin.pinned_version, pin.current_version, pin.changed, pin.body, res.body.complete];
  }, [1, 2, true, undefined, true]);
  await r.check('resume/unreadable-source-is-partial-not-complete', async () => {
    const { tokens, call } = await setup();
    await call(tokens.agent, '/v1/docs/publish', doc('one', 'key-rs0001'));
    await start(call, tokens.agent, 's6', 'w1', 'start-0001');
    await cp(call, tokens.agent, 's6', 1, 1, {}, 'cp-00001', { docs: { [DOC]: 1 } });
    const res = await call(tokens.handoffonly, '/v1/handoff/resume?session=s6');
    return [res.body.complete, res.body.partial, res.body.partial_reasons.map((x: any) => x.source).sort()];
  }, [false, true, ['docs', 'issues', 'lessons']]);
  await r.check('resume/cancelled-attempt-rejects-checkpoint', async () => {
    const { tokens, call } = await setup(), t = tokens.agent;
    await start(call, t, 's7', 'w1', 'start-0001');
    const c = await call(t, '/v1/handoff/cancel', { attempt_id: 's7#1', reason: 'owner stop', idempotency_key: 'cancel-001' });
    const after = await cp(call, t, 's7', 1, 1, {}, 'cp-00001');
    return [c.body.state, after.body.error];
  }, ['cancelled', 'attempt_not_running']);
  await r.check('interrupted-delivery/outbox-recovers-without-loss', async () => {
    const { db, env, tokens, call } = await setup();
    const real = env.CACHE.put.bind(env.CACHE);
    (env.CACHE as any).put = async () => { throw new Error('kv_down'); };
    const p = await call(tokens.publisher, '/v1/docs/publish', doc('one', 'key-rs0001'));
    const pend = () => (db.prepare('SELECT COUNT(*) n FROM outbox WHERE applied_at IS NULL').get() as any).n;
    const before = pend();
    (env.CACHE as any).put = real;
    const later = new Date(Date.now() + OUTBOX_BACKOFF_BASE_S * 1000 + 1000);
    const rec = await recoverOutbox(env, later);
    const again = await recoverOutbox(env, later);
    return [p.status, before, rec, pend(), again];
  }, [201, 1, { applied: 1, failed: 0 }, 0, { applied: 0, failed: 0 }]);
  await r.check('wait/wait_id-survives-hub-restart', async () => {
    const h = await setup();
    const machine = 'm_' + 'a'.repeat(32);
    h.db.prepare("INSERT INTO machines VALUES (?, 'unused','personal','personal-docs','2026-01-01',NULL)").run(machine);
    h.db.prepare("INSERT INTO connector_status(machine_id,sidecar_version,last_seq,outbox_depth,dropped_for_boundary,last_heartbeat_at) VALUES (?,'test',0,0,0,?)").run(machine, new Date().toISOString());
    const values = new Map<string, any>();
    const storage = { get: async (k: string) => values.get(k), put: async (k: string, v: any) => { values.set(k, structuredClone(v)); },
      delete: async (k: string) => values.delete(k), list: async () => values, setAlarm: async () => {} } as unknown as DurableObjectStorage;
    let hub = new WaitHub(storage, h.env);
    (h.env as any).FLEET_WAIT = { idFromName: () => '', get: () => ({ fetch: (u: string, i: any) => hub.fetch(new Request(u, i)) }) };
    const first = await h.call(h.tokens.fleet, '/v1/fleet/wait', { condition: { repo: 'ariaxhan/fleet-mcp' }, timeout_s: 0 });
    const observed = new Date().toISOString();
    h.db.prepare(`INSERT INTO change_events (tenant_id,namespace_id,kind,name,version,change_kind,source_repo,actor_principal_id,created_at) VALUES ('personal','personal-docs','fleet_event','flight/done',1,'created','ariaxhan/fleet-mcp','t',?)`).run(observed);
    const seq = (h.db.prepare('SELECT MAX(seq) s FROM change_events').get() as any).s;
    h.db.prepare('INSERT INTO fleet_events VALUES (?,?,?,?,?,?,?,?,?,?)').run(machine, Number(seq), String(seq), 'ariaxhan/fleet-mcp#14', 'ariaxhan/fleet-mcp', '14', 'done', observed, observed, seq);
    hub = new WaitHub(storage, h.env); // simulated Durable Object restart
    const resumed = await h.call(h.tokens.fleet, '/v1/fleet/wait', { wait_id: first.body.wait_id, timeout_s: 0 });
    return [first.body.met, resumed.body.met];
  }, [false, true]);
});
