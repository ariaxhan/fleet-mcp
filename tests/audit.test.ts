import { test } from 'node:test';
import assert from 'node:assert/strict';
import { setup } from './harness';
import { sanitizeAudit } from '../src/audit';
import { writeAudit, writeCompletionAudit } from '../src/auth';

test('versioned audit sanitizer drops unknown fields, secret-shaped IDs, unapproved digests and raw errors', async () => {
  const { env, db } = await setup();
  const secret = `fmt_${'a'.repeat(32)}.${'A'.repeat(43)}`;
  const e: any = { operation:'token_issue', correlationId:'audit-1234', result:secret,
    targetId:secret, contentDigest:'a'.repeat(64), headers:{ authorization:secret }, note:secret,
    latencyMs:-1, size:{secret} };
  assert.deepEqual(sanitizeAudit(e), { operation:'token_issue', correlationId:'audit-1234',
    result:'unknown_result', targetId:null, latencyMs:undefined });
  await writeAudit(env,e,new Date());
  const rows = db.prepare('SELECT * FROM audit').all();
  assert.ok(!JSON.stringify(rows).includes(secret));
  assert.equal((rows[0] as any).content_digest,null);
  assert.equal(sanitizeAudit({...e,operation:'raw secret body'}).operation,'unknown_operation');
});

test('completion recovery uses the same sanitizer before durable retry', async () => {
  const { env, db } = await setup();
  db.exec(`CREATE TRIGGER fail_audit BEFORE INSERT ON audit BEGIN SELECT RAISE(FAIL,'down'); END`);
  await writeCompletionAudit(env,{operation:'token_revoke',correlationId:'audit-5678',result:'upstream secret error',
    targetId:'https://secret.invalid/?token=secret'},new Date());
  const row = db.prepare('SELECT * FROM audit_recovery').get() as any;
  assert.equal(row.result,'unknown_result'); assert.equal(row.target_id,null);
});

test('retention preserves benchmark pins and immutable daily metadata summaries', async () => {
  const { retainAudit } = await import('../src/audit');
  const { env, db } = await setup();
  await writeAudit(env,{operation:'token_issue',correlationId:'audit-retention',result:'ok'},new Date('2025-01-01'));
  await writeAudit(env,{operation:'token_revoke',correlationId:'audit-pinned',result:'ok'},new Date('2025-01-01'));
  db.prepare('INSERT INTO audit_pins VALUES (?,?)').run(2,'fixture-benchmark');
  await retainAudit(env,new Date('2026-12-12'));
  assert.equal(db.prepare('SELECT COUNT(*) AS n FROM audit').get()!.n,1);
  assert.equal(db.prepare('SELECT SUM(calls) AS n FROM audit_summaries').get()!.n,2);
  await retainAudit(env,new Date('2026-12-13'));
  assert.equal(db.prepare('SELECT SUM(calls) AS n FROM audit_summaries').get()!.n,2);
  const secret='A'.repeat(43);
  assert.equal(sanitizeAudit({operation:'token_issue',correlationId:secret,result:'ok'}).correlationId,'invalid_correlation');
});

test('correlation sanitizer runs before metrics can persist a request header', async () => {
  const { correlationOf } = await import('../src/ops');
  const secret = 'A'.repeat(43);
  assert.notEqual(correlationOf(new Request('https://fixture',{headers:{'x-correlation-id':secret}})),secret);
});

test('late completion recovery versions a prior summary and overlapping replay cannot duplicate rows', async () => {
  const { retainAudit } = await import('../src/audit');
  const { reconcileAudit } = await import('../src/auth');
  const { env, db } = await setup();
  const old = new Date('2025-01-01'), now = new Date('2026-12-12');
  const event = {operation:'token_issue',correlationId:'audit-late-row',result:'ok'};
  await writeAudit(env,event,old); await retainAudit(env,now);
  db.exec(`CREATE TRIGGER fail_late BEFORE INSERT ON audit BEGIN SELECT RAISE(FAIL,'down'); END`);
  await writeCompletionAudit(env,event,old); db.exec('DROP TRIGGER fail_late');
  await Promise.all([reconcileAudit(env,now),reconcileAudit(env,now)]);
  assert.equal(db.prepare('SELECT COUNT(*) AS n FROM audit').get()!.n,1);
  await retainAudit(env,now);
  assert.equal(db.prepare('SELECT calls FROM audit_summaries').get()!.calls,2);
  assert.equal(db.prepare('SELECT COUNT(*) AS n FROM audit_summary_versions').get()!.n,2);
  await retainAudit(env,now);
  assert.equal(db.prepare('SELECT calls FROM audit_summaries').get()!.calls,2);
});

test('public context feed cannot expose control-plane token identifiers', async () => {
  const { env, db, tokens, call } = await setup();
  const first = await call(tokens.reader,'/v1/changes');
  const tokenId = 'b'.repeat(32);
  db.prepare(`INSERT INTO change_events (tenant_id,namespace_id,kind,name,version,change_kind,source_repo,actor_principal_id,created_at)
    VALUES ('personal','personal-docs','token',?,1,'created','ariaxhan/fleet-mcp','fixture',?)`).run(tokenId,new Date().toISOString());
  const next = await call(tokens.reader,'/v1/changes?cursor='+encodeURIComponent(first.body.next_cursor));
  assert.equal(next.status,200); assert.deepEqual(next.body.events,[]);
  assert.equal(next.body.has_more,false); assert.ok(!JSON.stringify(next.body).includes(tokenId));
});
