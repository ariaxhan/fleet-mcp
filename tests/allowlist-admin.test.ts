import test from 'node:test';
import assert from 'node:assert/strict';
import { setup } from './harness';
import type { Caller } from '../src/auth';
import { allowlistAdmin, effectiveSourceRepos, listAllowlist, resourceAllowed, RESOURCE_CLASSES } from '../src/allowlist-admin';

const actor: Caller = {tokenId:'admin-fixture',principalId:'admin',tenantId:'personal',namespaceId:'personal-docs',
  capabilities:['admin','auth:manage'],sourceRepos:['ariaxhan/fleet-mcp'],policyRevision:1};
const now = new Date('2026-12-12T12:00:00Z');
async function fixture() {
  const h = await setup();
  h.db.exec(`CREATE TABLE IF NOT EXISTS control_plane_assertion (value INTEGER NOT NULL CHECK(value=1)); CREATE TABLE IF NOT EXISTS resource_allowlist (tenant_id TEXT,namespace_id TEXT,principal_id TEXT,resource_class TEXT,
    resource_id TEXT,constraints_json TEXT,created_by TEXT,reason_code TEXT,created_at TEXT,PRIMARY KEY(tenant_id,namespace_id,principal_id,resource_class,resource_id));
    CREATE TABLE IF NOT EXISTS policy_subjects (tenant_id TEXT,namespace_id TEXT,principal_id TEXT,PRIMARY KEY(tenant_id,namespace_id,principal_id));`);
  h.db.prepare(`INSERT INTO tokens VALUES (?, 'fixture-verifier', 1, ?, ?, ?, ?, ?, 'fixture', ?, '2099-01-01T00:00:00Z', NULL)`)
    .run(actor.tokenId,actor.principalId,actor.tenantId,actor.namespaceId,JSON.stringify(actor.capabilities),JSON.stringify(actor.sourceRepos),now.toISOString());
  const seed = (kind:string,id:string,constraints = '{}') => h.db.prepare('INSERT INTO resource_allowlist VALUES (?,?,?,?,?,?,?,?,?)')
    .run(actor.tenantId,actor.namespaceId,actor.principalId,kind,id,constraints,actor.principalId,'initial_seed',now.toISOString());
  return {...h,seed};
}
test('every R3 policy resource class supports scoped grant, listing and revocation with revision and feed', async () => {
  const {env,db,seed} = await fixture();
  for (const [n,kind] of RESOURCE_CLASSES.entries()) {
    const id = kind === 'repo' ? 'ariaxhan/fleet-mcp' : kind === 'url' ? 'https://example.com/personal' : `fixture-${kind}`;
    seed(kind,id);
    const input = {principal_id:'agent',resource_class:kind,resource_id:id,reason_code:'fixture_grant',idempotency_key:`allowlist-${n}`};
    await allowlistAdmin(env,actor,input,now,'add');
    const agent = {...actor,principalId:'agent'};
    assert.equal(await resourceAllowed(env,agent,kind,id),true);
    const before = db.prepare('SELECT policy_revision AS r FROM namespaces').get()!.r;
    assert.equal((await allowlistAdmin(env,actor,input,now,'add')).body.replayed,true);
    assert.equal(db.prepare('SELECT policy_revision AS r FROM namespaces').get()!.r,before);
    await allowlistAdmin(env,actor,{...input,idempotency_key:`remove-${n}`},now,'remove');
    assert.equal(await resourceAllowed(env,agent,kind,id),false);
  }
  assert.equal((await listAllowlist(env,actor,{principal_id:'agent'})).body.entries instanceof Array,true);
  assert.equal(db.prepare("SELECT COUNT(*) AS n FROM change_events WHERE kind='policy'").get()!.n,RESOURCE_CLASSES.length*2);
});
test('grant ceiling, personal boundary, idempotency conflicts and namespace isolation fail closed',async()=>{
  const {env,seed} = await fixture();
  const input = {principal_id:'agent',resource_class:'repo' as const,resource_id:'ariaxhan/fleet-mcp',reason_code:'fixture_grant',idempotency_key:'grant-fixture'};
  await assert.rejects(allowlistAdmin(env,actor,input,now,'add'),{code:'grant_ceiling_exceeded'});
  seed('repo','ariaxhan/fleet-mcp');
  await assert.rejects(allowlistAdmin(env,actor,{...input,resource_id:'synthetic-excluded/repo'},now,'add'),{code:'source_not_allowlisted'});
  await allowlistAdmin(env,actor,input,now,'add');
  await assert.rejects(allowlistAdmin(env,actor,{...input,reason_code:'different_reason'},now,'add'),{code:'idempotency_conflict'});
  assert.deepEqual(await effectiveSourceRepos(env,{...actor,principalId:'agent'}),['ariaxhan/fleet-mcp']);
  await allowlistAdmin(env,actor,{...input,idempotency_key:'revoke-fixture'},now,'remove');
  assert.deepEqual(await effectiveSourceRepos(env,{...actor,principalId:'agent'}),[]);
  assert.deepEqual((await listAllowlist(env,{...actor,tenantId:'other'})).body.entries,[]);
});
test('constraints can narrow a grant but cannot remove actor restrictions',async()=>{
  const {env,seed} = await fixture(); seed('artifact','fixture-artifact','{"purpose":"verification"}');
  const input={principal_id:'agent',resource_class:'artifact' as const,resource_id:'fixture-artifact',reason_code:'fixture_grant',idempotency_key:'constraint-grant'};
  await assert.rejects(allowlistAdmin(env,actor,input,now,'add'),{code:'grant_ceiling_exceeded'});
  await allowlistAdmin(env,actor,{...input,constraints:{purpose:'verification',version:'1'}},now,'add');
});
test('removing a document grant denies cached and historical reads without changing source repo grant',async()=>{
  const {env,db,seed,tokens,call}=await fixture();
  const name='ariaxhan/fleet-mcp/policy-fixture.md';
  const written=await call(tokens.publisher,'/v1/docs/publish',{body:'synthetic personal fixture',change_note:'fixture',
    idempotency_key:'document-fixture',source:{repo:'ariaxhan/fleet-mcp',commit:'a'.repeat(40),path:'policy-fixture.md'},source_observed_at:now.toISOString()});
  assert.equal(written.status,201);
  seed('repo','ariaxhan/fleet-mcp');seed('document',name);seed('source_path',name);
  const input={principal_id:'reader',resource_class:'document' as const,resource_id:name,reason_code:'fixture_grant',idempotency_key:'document-allow'};
  await allowlistAdmin(env,actor,{...input,resource_class:'repo',resource_id:'ariaxhan/fleet-mcp',idempotency_key:'repo-fixture'},now,'add');
  await allowlistAdmin(env,actor,input,now,'add');
  await allowlistAdmin(env,actor,{...input,resource_class:'source_path',idempotency_key:'sourcepath-grant'},now,'add');
  const read=()=>call(tokens.reader,`/v1/docs/get?name=${encodeURIComponent(name)}&allow_stale=true`);
  assert.equal((await read()).status,200);
  await allowlistAdmin(env,actor,{...input,idempotency_key:'document-remove'},now,'remove');
  assert.equal((await read()).status,404);
  assert.equal((await call(tokens.reader,`/v1/docs/get?name=${encodeURIComponent(name)}&version=1`)).status,404);
  assert.equal(db.prepare("SELECT COUNT(*) AS n FROM resource_allowlist WHERE principal_id='reader' AND resource_class='repo'").get()!.n,1);
});

test('resource constraints require observed matching metadata and fail closed when absent',async()=>{
  const {env,seed}=await fixture(); seed('artifact','fixture-content','{"purpose":"verification"}');
  await allowlistAdmin(env,actor,{principal_id:'agent',resource_class:'artifact',resource_id:'fixture-content',constraints:{purpose:'verification'},reason_code:'fixture_grant',idempotency_key:'constraint-check'},now,'add');
  const agent={...actor,principalId:'agent'};
  assert.equal(await resourceAllowed(env,agent,'artifact','fixture-content'),false);
  assert.equal(await resourceAllowed(env,agent,'artifact','fixture-content',{purpose:'other'}),false);
  assert.equal(await resourceAllowed(env,agent,'artifact','fixture-content',{purpose:'verification'}),true);
});
test('concurrent removal of actor grant aborts the whole policy batch',async()=>{
  const {env,db,seed}=await fixture();seed('artifact','fixture-race');
  const batch=env.DB.batch.bind(env.DB);
  env.DB.batch=(async statements=>{
    db.prepare("DELETE FROM resource_allowlist WHERE principal_id='admin' AND resource_class='artifact' AND resource_id='fixture-race'").run();
    return batch(statements);
  }) as typeof env.DB.batch;
  await assert.rejects(allowlistAdmin(env,actor,{principal_id:'agent',resource_class:'artifact',resource_id:'fixture-race',reason_code:'fixture_grant',idempotency_key:'grant-race-fixture'},now,'add'));
  assert.equal(db.prepare("SELECT COUNT(*) AS n FROM resource_allowlist WHERE principal_id='agent'").get()!.n,0);
  assert.equal(db.prepare('SELECT COUNT(*) AS n FROM idempotency').get()!.n,0);
  assert.equal(db.prepare("SELECT COUNT(*) AS n FROM change_events WHERE kind='policy'").get()!.n,0);
});

test('revoked actor cannot mutate a policy with a stale caller snapshot',async()=>{
  const {env,db,seed}=await fixture();seed('artifact','fixture-revoked');
  db.prepare('UPDATE tokens SET revoked_at=? WHERE token_id=?').run(now.toISOString(),actor.tokenId);
  await assert.rejects(allowlistAdmin(env,actor,{principal_id:'agent',resource_class:'artifact',resource_id:'fixture-revoked',reason_code:'fixture_grant',idempotency_key:'revoked-actor-fixture'},now,'add'));
  assert.equal(db.prepare("SELECT COUNT(*) AS n FROM resource_allowlist WHERE principal_id='agent'").get()!.n,0);
  assert.equal(db.prepare('SELECT COUNT(*) AS n FROM idempotency').get()!.n,0);
  assert.equal(db.prepare("SELECT COUNT(*) AS n FROM change_events WHERE kind='policy'").get()!.n,0);
});

test('reference listing and cached deltas obey per-version resource and path grants',async()=>{
  const {env,db,tokens,call}=await fixture();
  const {listReferences,getDoc,referenceWhatChanged,changes}=await import('../src/core');
  const name='ariaxhan/fleet-mcp/reference-policy.md';
  for(const version of [1,2]) {
    const result=await call(tokens.publisher,'/v1/docs/publish',{body:`version ${version}: synthetic personal fixture`,change_note:'fixture',
      expected_version:version===1?undefined:1,idempotency_key:`reference-version-${version}`,source:{repo:'ariaxhan/fleet-mcp',commit:'a'.repeat(40),path:'reference-policy.md'},source_observed_at:now.toISOString()});
    assert.equal(result.status,201);
  }
  const reader={...actor,principalId:'reader',capabilities:['context:read']};
  // Populate the immutable delta cache before narrowing the policy.
  await referenceWhatChanged(env,reader,'doc',name,'1',now);
  db.prepare('INSERT INTO policy_subjects VALUES (?,?,?)').run(reader.tenantId,reader.namespaceId,reader.principalId);
  const grant=(kind:string,constraints:Record<string,string>)=>db.prepare('INSERT INTO resource_allowlist VALUES (?,?,?,?,?,?,?,?,?)')
    .run(reader.tenantId,reader.namespaceId,reader.principalId,kind,name,JSON.stringify(constraints),'admin','fixture_grant',now.toISOString());
  grant('document',{version:'2'});grant('source_path',{});
  assert.equal(((await listReferences(env,reader,'doc',null,50,now)).body.resources as any[]).length,1);
  await assert.rejects(referenceWhatChanged(env,reader,'doc',name,'1',now),{code:'delta_unavailable'});
  await assert.rejects(getDoc(env,reader,{name,version:'1',since_version:null,max_age_s:null,allow_stale:'true',consistency:'cached'},now),{code:'not_found'});
  db.prepare("DELETE FROM resource_allowlist WHERE principal_id='reader' AND resource_class='source_path'").run();
  assert.deepEqual((await listReferences(env,reader,'doc',null,50,now)).body.resources,[]);
  assert.deepEqual((await changes(env,reader,null,now)).body.resources,[]);
});

test('audit sanitizer recognizes new reference read operations without accepting arbitrary fields',async()=>{
  const {sanitizeAudit}=await import('../src/audit');
  for(const operation of ['exemplar_get','exemplar_list','exemplar_list_docs','exemplar_what_changed','doc_what_changed']) {
    const sanitized=sanitizeAudit({operation,correlationId:'fixture-correlation',result:'ok',targetId:'fixture.md',body:'private'} as any);
    assert.equal(sanitized.operation,operation);
    assert.equal('body' in sanitized,false);
  }
});
