import test from 'node:test';
import assert from 'node:assert/strict';
import { setup } from './harness';
import { authenticate, type Caller } from '../src/auth';
import { issueToken, rotateToken, revokeToken, getToken, expireTokenOverlaps } from '../src/token-admin';
const now=new Date('2026-12-12T00:00:00Z');
const admin:Caller={tokenId:'administrator',principalId:'owner',tenantId:'personal',namespaceId:'personal-docs',
  capabilities:['admin','auth:manage','context:read'],sourceRepos:['ariaxhan/fleet-mcp'],policyRevision:1};
const fresh=(db:any):Caller=>({...admin,policyRevision:Number(db.prepare(`SELECT policy_revision FROM namespaces WHERE tenant_id='personal' AND namespace_id='personal-docs'`).get().policy_revision)});
const input={idempotency_key:'issue-0001',reason:'issue',principal_id:'reviewer:test',capabilities:['context:read'],source_repos:['ariaxhan/fleet-mcp']};
async function fixture(){const h=await setup();h.db.prepare(`INSERT INTO tokens VALUES ('administrator','verifier',1,'owner','personal','personal-docs','[]','[]','test','2026-01-01','2099-01-01T00:00:00Z',NULL)`).run();h.db.exec(`CREATE TABLE IF NOT EXISTS control_plane_assertion (value INTEGER CHECK(value=1)); CREATE TABLE IF NOT EXISTS token_lifecycle (token_id TEXT PRIMARY KEY,predecessor_id TEXT,overlap_deadline TEXT,reason TEXT)`);return h;}
const auth=(token:string,env:any,date=now)=>authenticate(new Request('https://fixture',{headers:{authorization:`Bearer ${token}`}}),env,date);
test('issue returns secret once, stores only verifier, scopes metadata lookup and enforces delegation',async()=>{
  const {env,db}=await fixture();const issued=await issueToken(env,fresh(db),input,now);
  const token=String(issued.body.token);assert.match(token,/^fmt_[a-f0-9]{32}\.[\w-]{43}$/);assert.ok(await auth(token,env));
  assert.equal((await issueToken(env,fresh(db),input,now)).body.token,undefined);
  assert.equal((await getToken(env,fresh(db),String(issued.body.token_id))).body.verifier,undefined);
  assert.ok(!JSON.stringify(db.prepare('SELECT * FROM tokens').all()).includes(token));
  assert.ok(!JSON.stringify(db.prepare('SELECT * FROM idempotency').all()).includes(token));
  await assert.rejects(issueToken(env,{...fresh(db),capabilities:['auth:manage']},input,now),/forbidden/);
  await assert.rejects(issueToken(env,fresh(db),{...input,idempotency_key:'issue-0002',capabilities:['issue:comment']},now),/invalid_input/);
  await assert.rejects(getToken(env,{...fresh(db),namespaceId:'other'},String(issued.body.token_id)),/not_found/);
});
test('rotation overlap cannot extend predecessor expiry and revocation invalidates immediately',async()=>{
  const {env,db}=await fixture();const old=await issueToken(env,fresh(db),{...input,expires_at:'2026-12-12T01:00:00Z'},now);
  const next=await rotateToken(env,fresh(db),{token_id:old.body.token_id,idempotency_key:'rotate-0001',reason:'rotation',overlap_s:86400},now);
  assert.notEqual(next.body.token_id,old.body.token_id);assert.equal(next.body.overlap_deadline,'2026-12-12T01:00:00.000Z');
  assert.ok(await auth(String(old.body.token),env,new Date('2026-12-12T00:59:59Z')));
  assert.equal(await auth(String(old.body.token),env,new Date('2026-12-12T01:00:00Z')),null);
  await expireTokenOverlaps(env,new Date('2026-12-12T01:00:00Z'));
  assert.ok(db.prepare('SELECT revoked_at FROM tokens WHERE token_id=?').get(String(old.body.token_id))?.revoked_at);
  const revoke={token_id:next.body.token_id,idempotency_key:'revoke-0001',reason:'compromise'};
  await revokeToken(env,fresh(db),revoke,now);assert.equal(await auth(String(next.body.token),env),null);
  assert.equal((await revokeToken(env,fresh(db),revoke,now)).body.replayed,true);
  await assert.rejects(rotateToken(env,fresh(db),{token_id:next.body.token_id,idempotency_key:'rotate-0002',reason:'rotation'},now),/token_inactive/);
});
test('ordinary expiry is persisted with policy revision and new subjects have no implicit source grants',async()=>{
  const {env,db}=await fixture();
  const issued=await issueToken(env,fresh(db),{...input,expires_at:'2026-12-12T00:01:00Z'},now);
  assert.deepEqual((await auth(String(issued.body.token),env))?.sourceRepos,[]);
  const before=Number(db.prepare(`SELECT policy_revision FROM namespaces WHERE tenant_id='personal' AND namespace_id='personal-docs'`).get()?.policy_revision);
  await expireTokenOverlaps(env,new Date('2026-12-12T00:01:00Z'));
  assert.equal(db.prepare('SELECT revoked_at FROM tokens WHERE token_id=?').get(String(issued.body.token_id))?.revoked_at,'2026-12-12T00:01:00.000Z');
  const after=Number(db.prepare(`SELECT policy_revision FROM namespaces WHERE tenant_id='personal' AND namespace_id='personal-docs'`).get()?.policy_revision);
  assert.equal(after,before+1);
  await expireTokenOverlaps(env,new Date('2026-12-12T00:01:00Z'));
  assert.equal(Number(db.prepare(`SELECT policy_revision FROM namespaces WHERE tenant_id='personal' AND namespace_id='personal-docs'`).get()?.policy_revision),after);
  await assert.rejects(issueToken(env,fresh(db),{...input,idempotency_key:'expiry-ceiling',expires_at:'2100-01-01T00:00:00Z'},now),/invalid_input/);
});
test('issuer revocation before the mutation batch rolls back issuance',async()=>{
  const {env,db}=await fixture();
  const batch=env.DB.batch.bind(env.DB);
  env.DB.batch=(async (statements:any[])=>{
    db.prepare('UPDATE tokens SET revoked_at=? WHERE token_id=?').run(now.toISOString(),admin.tokenId);
    return batch(statements);
  }) as typeof env.DB.batch;
  const count=Number(db.prepare('SELECT COUNT(*) AS n FROM tokens').get()?.n);
  await assert.rejects(issueToken(env,fresh(db),input,now),/token_conflict/);
  assert.equal(Number(db.prepare('SELECT COUNT(*) AS n FROM tokens').get()?.n),count);
  assert.equal(Number(db.prepare('SELECT COUNT(*) AS n FROM idempotency').get()?.n),0);
});
test('source policy revision changing before commit denies stale delegation',async()=>{
  const {env,db}=await fixture(); const caller=fresh(db),batch=env.DB.batch.bind(env.DB);
  env.DB.batch=(async(statements:any[])=>{
    db.prepare(`UPDATE namespaces SET policy_revision=policy_revision+1 WHERE tenant_id='personal' AND namespace_id='personal-docs'`).run();
    return batch(statements);
  }) as typeof env.DB.batch;
  await assert.rejects(issueToken(env,caller,input,now),/token_conflict/);
  assert.equal(Number(db.prepare(`SELECT COUNT(*) AS n FROM tokens WHERE principal_id='reviewer:test'`).get()?.n),0);
});
test('target revocation during rotation cannot create a successor',async()=>{
  const {env,db}=await fixture();const old=await issueToken(env,fresh(db),input,now),caller=fresh(db);
  const batch=env.DB.batch.bind(env.DB);
  env.DB.batch=(async(statements:any[])=>{
    db.prepare('UPDATE tokens SET revoked_at=? WHERE token_id=?').run(now.toISOString(),String(old.body.token_id));
    return batch(statements);
  }) as typeof env.DB.batch;
  await assert.rejects(rotateToken(env,caller,{token_id:old.body.token_id,idempotency_key:'race-rotate',reason:'rotation'},now),/token_conflict/);
  assert.equal(Number(db.prepare('SELECT COUNT(*) AS n FROM token_lifecycle WHERE predecessor_id=?').get(String(old.body.token_id))?.n),0);
});
