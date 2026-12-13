import { test } from 'node:test';
import assert from 'node:assert/strict';
import { setup } from './harness';
import { applyOutbox } from '../src/core';
import { fleetListJobs, readJob } from '../src/jobs';
import type { Caller } from '../src/auth';

const caller = { tenantId: 'personal', namespaceId: 'personal-docs', principalId: 'fixture',
  capabilities: ['fleet:read'], sourceRepos: ['ariaxhan/fleet-mcp'] } as Caller;
const now = new Date();
const id = 'a'.repeat(8) + '-aaaa-aaaa-aaaa-' + 'a'.repeat(12);
async function rig() {
  const s = await setup();
  s.db.prepare(`INSERT INTO machines VALUES ('machine', 'fixture-key', 'personal', 'personal-docs', ?, NULL)`).run(now.toISOString());
  const insert = (jobId = id, params = { repo: 'ariaxhan/fleet-mcp' }) => s.db.prepare(`INSERT INTO connector_jobs
    (job_id, tenant_id, namespace_id, machine_id, kind, params_json, status, max_attempts, expires_at, created_at, updated_at)
    VALUES (?, 'personal', 'personal-docs', 'machine', 'checkout_state', ?, 'queued', 3, '2099-01-01', ?, ?)`)
    .run(jobId, JSON.stringify(params), now.toISOString(), now.toISOString());
  return { ...s, insert };
}

test('job transitions and recoverable fanout commit atomically and unchanged status adds no event', async () => {
  const { db, insert } = await rig();
  insert();
  db.prepare("UPDATE connector_jobs SET status='leased', attempts=1 WHERE job_id=?").run(id);
  db.prepare("UPDATE connector_jobs SET status='done', source_observed_at=? WHERE job_id=?").run(now.toISOString(), id);
  db.prepare("UPDATE connector_jobs SET status='done' WHERE job_id=?").run(id);
  const rows = db.prepare("SELECT version, source_repo, source_observed_at, job_status FROM change_events WHERE kind='connector_job' ORDER BY seq").all();
  assert.deepEqual(rows.map(r => r.version), [1, 2, 3]);
  assert.deepEqual(rows.map(r => r.job_status), ['queued', 'leased', 'done']);
  assert.ok(rows.every(r => r.source_repo === 'ariaxhan/fleet-mcp'));
  assert.equal(rows[2].source_observed_at, now.toISOString());
  assert.equal(db.prepare('SELECT COUNT(*) AS n FROM outbox').get()!.n, 3);
  db.exec('BEGIN');
  db.prepare("UPDATE connector_jobs SET status='failed' WHERE job_id=?").run(id);
  db.exec('ROLLBACK');
  assert.equal(db.prepare('SELECT COUNT(*) AS n FROM outbox').get()!.n, 3);
  assert.equal(db.prepare('SELECT status FROM connector_jobs WHERE job_id=?').get(id)!.status, 'done');
});

test('fanout failures stay pending and recover without a new job write', async () => {
  const { env, db, insert } = await rig();
  insert();
  let fail = true, notified = 0;
  env.FLEET_WAIT = { idFromName: (n: string) => n, get: () => ({ fetch: async () => {
    notified++; return new Response('', { status: fail ? 503 : 200 });
  } }) } as any;
  const first = await applyOutbox(env, caller, now);
  assert.equal(first.failed, 1);
  assert.equal(db.prepare('SELECT applied_at FROM outbox').get()!.applied_at, null);
  fail = false;
  const retry = await applyOutbox(env, caller, new Date(now.getTime() + 10000));
  assert.equal(retry.applied, 1);
  assert.equal(notified, 2);
  assert.ok(db.prepare('SELECT applied_at FROM outbox').get()!.applied_at);
});

test('status excludes repo-less and invisible jobs, and revoked machines disappear', async () => {
  const { env, db, insert } = await rig();
  insert();
  insert(crypto.randomUUID(), {} as any);
  insert(crypto.randomUUID(), { repo: 'synthetic-excluded/repo' });
  const listed = await fleetListJobs(env, caller, now);
  assert.equal((listed.body as any).jobs.length, 1);
  assert.equal(db.prepare("SELECT source_repo FROM change_events WHERE name<>? AND source_repo='' LIMIT 1").get(id)!.source_repo, '');
  db.prepare('UPDATE machines SET revoked_at=?').run(now.toISOString());
  assert.equal(((await fleetListJobs(env, caller, now)).body as any).jobs.length, 0);
  await assert.rejects(readJob(env, caller, new URLSearchParams({ id }), now), (e: any) => e.code === 'not_found');
});

test('expiry sweeps publish durable terminal state and preserve a completed transition after later changes', async () => {
  const { db, env, insert } = await rig();
  insert();
  db.prepare("UPDATE connector_jobs SET expires_at='2000-01-01' WHERE job_id=?").run(id);
  const result = await fleetListJobs(env, caller, now);
  assert.equal((result.body as any).jobs[0].status, 'unavailable');
  assert.equal(db.prepare("SELECT job_status FROM change_events WHERE name=? ORDER BY seq DESC LIMIT 1").get(id)!.job_status, 'unavailable');
  db.prepare("UPDATE connector_jobs SET status='done' WHERE job_id=?").run(id);
  db.prepare("UPDATE connector_jobs SET status='failed' WHERE job_id=?").run(id);
  assert.equal(db.prepare("SELECT COUNT(*) AS n FROM change_events WHERE name=? AND job_status='done'").get(id)!.n, 1);
});

test('late sidecar completion cannot revive an expired job', async () => {
  const { db, env, insert } = await rig();
  insert();
  db.prepare("UPDATE connector_jobs SET status='leased', expires_at='2000-01-01' WHERE job_id=?").run(id);
  const { jobResult } = await import('../src/jobs');
  const result = await jobResult(env, { machineId: 'machine', tenantId: 'personal', namespaceId: 'personal-docs' },
    new TextEncoder().encode(JSON.stringify({ job_id: id, status: 'done', reason_code: 'ok', observed_at: now.toISOString() })), now);
  assert.equal((result.body as any).status, 'unavailable');
  assert.equal((result.body as any).duplicate, true);
  assert.equal(db.prepare("SELECT job_status FROM change_events WHERE name=? ORDER BY seq DESC LIMIT 1").get(id)!.job_status, 'unavailable');
});

test('signed sidecar ingestion and completion drive live flight and job surfaces', async () => {
  const { generateKeyPairSync } = await import('node:crypto');
  const { handle } = await import('../src/handler');
  // @ts-ignore: plain ESM sidecar module
  const { signRequest } = await import('../sidecar/fleet-sidecar.mjs');
  const { env, db, call, tokens } = await setup();
  const { publicKey, privateKey } = generateKeyPairSync('ed25519');
  const machineId = 'm_' + 'f'.repeat(32);
  db.prepare(`INSERT INTO machines VALUES (?, ?, 'personal', 'personal-docs', ?, NULL)`)
    .run(machineId, publicKey.export({ format: 'der', type: 'spki' }).subarray(12).toString('base64url'), now.toISOString());
  const signed = async (method: string, path: string, payload?: unknown) => {
    const body = payload === undefined ? '' : JSON.stringify(payload);
    const response = await handle(new Request('https://fixture' + path, { method,
      body: method === 'GET' ? undefined : body, headers: signRequest(privateKey, machineId, method, path, body) }), env);
    assert.equal(response.status, 200);
    return await response.json() as any;
  };
  const observed = new Date(Date.now() - 5000).toISOString();
  const ingested = await signed('POST', '/ingest/fleet', { sidecar_version: 'fixture',
    heartbeat: { last_seq: 1, outbox_depth: 0, dropped_for_boundary: 0 }, records: [{ type: 'fleet_event',
      seq: 1, event_key: 'fixture:flight', task_id: 'ariaxhan/fleet-mcp#22', repo: 'ariaxhan/fleet-mcp',
      attempt_id: '42', event_kind: 'started', observed_at: observed }] });
  assert.equal(ingested.accepted, 1);
  const flights = await call(tokens.fleet, '/v1/fleet/list');
  assert.equal(flights.body.flights[0].source_observed_at, observed);
  assert.equal(flights.body.flights[0].status, 'started');
  const jobId = crypto.randomUUID();
  db.prepare(`INSERT INTO connector_jobs (job_id,tenant_id,namespace_id,machine_id,kind,params_json,status,max_attempts,expires_at,created_at,updated_at)
    VALUES (?,'personal','personal-docs',?,'checkout_state',?,'queued',3,'2099-01-01',?,?)`)
    .run(jobId, machineId, JSON.stringify({ repo: 'ariaxhan/fleet-mcp' }), now.toISOString(), now.toISOString());
  const work = await signed('GET', '/connector/work');
  assert.equal(work.job.job_id, jobId);
  await signed('POST', '/connector/result', { job_id: jobId, status: 'done', reason_code: 'ok', observed_at: observed });
  const jobs = await call(tokens.fleet, '/v1/fleet/jobs');
  assert.equal(jobs.body.jobs[0].status, 'done');
  assert.equal(jobs.body.jobs[0].source_observed_at, observed);
});

test('job listing filters before pagination and binds cursors to caller and state', async () => {
  const { db, env, insert } = await rig();
  insert(); insert('b'.repeat(8)+'-bbbb-bbbb-bbbb-'+'b'.repeat(12));
  insert(crypto.randomUUID(), {repo:'synthetic-excluded/repo'});
  const first = (await fleetListJobs(env,caller,now,new URLSearchParams({limit:'1',state:'queued'}))).body as any;
  assert.equal(first.jobs.length,1); assert.ok(first.next_cursor);
  const second = (await fleetListJobs(env,caller,now,new URLSearchParams({limit:'1',state:'queued',cursor:first.next_cursor}))).body as any;
  assert.equal(second.jobs.length,1); assert.notEqual(first.jobs[0].job_id,second.jobs[0].job_id);
  assert.equal(second.next_cursor,null);
  await assert.rejects(fleetListJobs(env,caller,now,new URLSearchParams({state:'done',cursor:first.next_cursor})),(e:any)=>e.code==='invalid_cursor');
  await assert.rejects(fleetListJobs(env,{...caller,principalId:'another'},now,new URLSearchParams({state:'queued',cursor:first.next_cursor})),(e:any)=>e.code==='invalid_cursor');
  assert.equal(db.prepare('SELECT COUNT(*) n FROM connector_jobs').get()!.n,3);
});


test('Fleet job reads do not expose private probe or lesson job params',async()=>{
  const {env,insert}=await rig();
  const privateId=crypto.randomUUID();insert(privateId,{} as any);
  await assert.rejects(readJob(env,caller,new URLSearchParams({id:privateId}),now,true),(e:any)=>e.code==='not_found');
});
