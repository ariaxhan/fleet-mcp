import type { Env } from './handler';
import { type Caller, hmacHex, hex, sha256Hex } from './auth';
import { CoreError, PERSONAL_SOURCE_REPOS, type Outcome } from './core';

const DAY = 86_400_000;
const reasons = ['issue', 'rotation', 'compromise', 'retired', 'access_removed'] as const;
function authority(c: Caller) {
  if (!c.capabilities.includes('admin') || !c.capabilities.includes('auth:manage')) throw new CoreError(403, 'forbidden');
}
function base(c: Caller, input: any) {
  authority(c);
  if (!input || typeof input.idempotency_key !== 'string' || !/^[\w.-]{8,128}$/.test(input.idempotency_key)
    || !reasons.includes(input.reason)) throw new CoreError(400, 'invalid_input');
}
const metadata = (r: any) => ({ token_id: r.token_id, principal_id: r.principal_id, tenant_id: r.tenant_id,
  namespace_id: r.namespace_id, capabilities: JSON.parse(r.capabilities), source_repos: JSON.parse(r.source_repos),
  issuer: r.issuer, created_at: r.created_at, expires_at: r.expires_at, revoked_at: r.revoked_at,
  predecessor_id: r.predecessor_id ?? null, overlap_deadline: r.overlap_deadline ?? null });
async function row(env: Env, c: Caller, id: string) {
  if (!/^[a-f0-9]{32}$/.test(id ?? '')) throw new CoreError(400, 'invalid_input');
  const r = await env.DB.prepare(`SELECT t.*, l.predecessor_id, l.overlap_deadline FROM tokens t
    LEFT JOIN token_lifecycle l ON l.token_id=t.token_id WHERE t.token_id=? AND t.tenant_id=? AND t.namespace_id=?`)
    .bind(id,c.tenantId,c.namespaceId).first<any>();
  if (!r) throw new CoreError(404,'not_found');
  return r;
}
async function prior(env: Env,c: Caller, tool: string,input: any) {
  const hash = await sha256Hex(JSON.stringify(input));
  const p = await env.DB.prepare('SELECT request_hash,result FROM idempotency WHERE token_id=? AND tool=? AND idempotency_key=?')
    .bind(c.tokenId,tool,input.idempotency_key).first<any>();
  if (p && p.request_hash !== hash) throw new CoreError(409,'idempotency_conflict');
  return { hash, outcome: p ? { body: {...JSON.parse(p.result),replayed:true,secret_available:false} } as Outcome : null };
}
function receipt(env: Env,c: Caller,tool: string,input: any,hash: string,body: unknown,now: Date) {
  return env.DB.prepare('INSERT INTO idempotency VALUES (?,?,?,?,?,?)')
    .bind(c.tokenId,tool,input.idempotency_key,hash,JSON.stringify(body),now.toISOString());
}
function actorGuard(env: Env,c: Caller,now: Date) {
  return [env.DB.prepare(`INSERT INTO control_plane_assertion(value) SELECT CASE WHEN EXISTS(
    SELECT 1 FROM tokens t JOIN namespaces n ON n.tenant_id=t.tenant_id AND n.namespace_id=t.namespace_id
    WHERE t.token_id=? AND t.tenant_id=? AND t.namespace_id=? AND t.principal_id=?
    AND t.revoked_at IS NULL AND t.expires_at>? AND n.policy_revision=?) THEN 1 ELSE 0 END`)
    .bind(c.tokenId,c.tenantId,c.namespaceId,c.principalId,now.toISOString(),c.policyRevision),
    env.DB.prepare('DELETE FROM control_plane_assertion')];
}
function event(env: Env,c: Caller,id: string,kind: string,now: Date) {
  return [env.DB.prepare(`INSERT INTO change_events (tenant_id,namespace_id,kind,name,version,change_kind,source_repo,actor_principal_id,created_at)
    VALUES (?,?,'token',?,(SELECT policy_revision FROM namespaces WHERE tenant_id=? AND namespace_id=?),?,?,?,?)`)
    .bind(c.tenantId,c.namespaceId,id,c.tenantId,c.namespaceId,kind,c.sourceRepos[0]??'ariaxhan/fleet-mcp',c.principalId,now.toISOString()),
    env.DB.prepare('INSERT INTO outbox (seq) VALUES (last_insert_rowid())')];
}
export async function getToken(env: Env,c: Caller,id: string): Promise<Outcome> {
  authority(c); return {body:metadata(await row(env,c,id)),targetId:id};
}
export async function issueToken(env: Env,c: Caller,input: any,now: Date): Promise<Outcome> {
  return create(env,c,input,now,false);
}
export async function rotateToken(env: Env,c: Caller,input: any,now: Date): Promise<Outcome> {
  return create(env,c,input,now,true);
}
async function create(env: Env,c: Caller,input: any,now: Date,rotate: boolean): Promise<Outcome> {
  base(c,input);
  const tool = rotate ? 'token_rotate' : 'token_issue';
  const p = await prior(env,c,tool,input); if (p.outcome) return p.outcome;
  const old = rotate ? await row(env,c,input.token_id) : null;
  if (old && (old.revoked_at || Date.parse(old.expires_at)<=now.getTime())) throw new CoreError(409,'token_inactive');
  const principal = old?.principal_id ?? input.principal_id;
  const caps = old ? JSON.parse(old.capabilities) : input.capabilities;
  const repos = old ? JSON.parse(old.source_repos) : input.source_repos;
  const actor = await env.DB.prepare('SELECT expires_at FROM tokens WHERE token_id=? AND revoked_at IS NULL').bind(c.tokenId).first<{expires_at:string}>();
  if (!actor || Date.parse(actor.expires_at)<=now.getTime()) throw new CoreError(403,'forbidden');
  const expiry = input.expires_at ?? new Date(Math.min(now.getTime()+90*DAY,Date.parse(actor.expires_at))).toISOString();
  if (typeof principal !== 'string' || !/^[\w:.-]{1,128}$/.test(principal)
    || !Array.isArray(caps) || !caps.length || caps.some((v: unknown)=>typeof v!=='string'||!c.capabilities.includes(v))
    || !Array.isArray(repos) || repos.some((v: unknown)=>typeof v!=='string'||!c.sourceRepos.includes(v)||!PERSONAL_SOURCE_REPOS.includes(v))
    || typeof expiry!=='string'||!Number.isFinite(Date.parse(expiry))||Date.parse(expiry)<=now.getTime()||Date.parse(expiry)>Date.parse(actor.expires_at)) throw new CoreError(400,'invalid_input');
  const overlap = input.overlap_s ?? 0;
  if (rotate && (!Number.isInteger(overlap)||overlap<0||overlap>86400)) throw new CoreError(400,'invalid_input');
  if (!env.TOKEN_HMAC_KEY) throw new CoreError(503,'policy_unavailable');
  const id=hex(crypto.getRandomValues(new Uint8Array(16)).buffer);
  const bytes=crypto.getRandomValues(new Uint8Array(32));
  const secret=btoa(String.fromCharCode(...bytes)).replace(/=/g,'').replace(/\+/g,'-').replace(/\//g,'_');
  const token=`fmt_${id}.${secret}`, at=now.toISOString();
  const deadline=old?new Date(Math.min(Date.parse(old.expires_at),now.getTime()+overlap*1000)).toISOString():null;
  const body={token_id:id,principal_id:principal,expires_at:new Date(expiry).toISOString(),predecessor_id:old?.token_id??null,overlap_deadline:deadline};
  const statements=[...actorGuard(env,c,now),env.DB.prepare(`INSERT INTO tokens (token_id,verifier,key_version,principal_id,tenant_id,namespace_id,capabilities,source_repos,issuer,created_at,expires_at,revoked_at)
    VALUES (?,?,1,?,?,?,?,?,?,?,?,NULL)`).bind(id,await hmacHex(env.TOKEN_HMAC_KEY,token),principal,c.tenantId,c.namespaceId,JSON.stringify(caps),JSON.stringify(repos),c.principalId,at,body.expires_at),
    env.DB.prepare('INSERT INTO token_lifecycle (token_id,predecessor_id,overlap_deadline,reason) VALUES (?,?,?,?)').bind(id,old?.token_id??null,deadline,input.reason),
    receipt(env,c,tool,input,p.hash,body,now)];
  if (!old) statements.push(env.DB.prepare(`INSERT OR IGNORE INTO policy_subjects (tenant_id,namespace_id,principal_id)
    SELECT ?,?,? WHERE NOT EXISTS (SELECT 1 FROM tokens WHERE tenant_id=? AND namespace_id=? AND principal_id=? AND token_id!=?)`)
    .bind(c.tenantId,c.namespaceId,principal,c.tenantId,c.namespaceId,principal,id));
  if(old) statements.unshift(env.DB.prepare(`INSERT INTO control_plane_assertion(value) SELECT CASE WHEN EXISTS (
    SELECT 1 FROM tokens WHERE token_id=? AND tenant_id=? AND namespace_id=? AND revoked_at IS NULL AND expires_at>?) THEN 1 ELSE 0 END`)
    .bind(old.token_id,c.tenantId,c.namespaceId,now.toISOString()),env.DB.prepare('DELETE FROM control_plane_assertion'));
  if(old) statements.push(env.DB.prepare('UPDATE tokens SET expires_at=MIN(expires_at,?) WHERE token_id=?').bind(deadline,old.token_id));
  statements.push(env.DB.prepare('UPDATE namespaces SET policy_revision=policy_revision+1 WHERE tenant_id=? AND namespace_id=?').bind(c.tenantId,c.namespaceId));
  statements.push(...event(env,c,id,rotate?'updated':'created',now));
  try {await env.DB.batch(statements);} catch {const raced=await prior(env,c,tool,input);if(raced.outcome)return raced.outcome;throw new CoreError(409,'token_conflict');}
  return {body:{...body,token,secret_available:true},status:201,targetId:id,audit:{reasonCode:input.reason}};
}
export async function revokeToken(env: Env,c: Caller,input: any,now: Date): Promise<Outcome> {
  base(c,input);const p=await prior(env,c,'token_revoke',input);if(p.outcome)return p.outcome;
  await row(env,c,input.token_id);
  const body={token_id:input.token_id,revoked:true};
  try { await env.DB.batch([...actorGuard(env,c,now),env.DB.prepare('UPDATE tokens SET revoked_at=COALESCE(revoked_at,?) WHERE token_id=?').bind(now.toISOString(),input.token_id),
    env.DB.prepare('UPDATE namespaces SET policy_revision=policy_revision+1 WHERE tenant_id=? AND namespace_id=?').bind(c.tenantId,c.namespaceId),
    receipt(env,c,'token_revoke',input,p.hash,body,now),...event(env,c,input.token_id,'updated',now)]); } catch {
    const raced=await prior(env,c,'token_revoke',input);if(raced.outcome)return raced.outcome;throw new CoreError(409,'token_conflict');
  }
  return {body,targetId:input.token_id,audit:{reasonCode:input.reason}};
}
/** Persist expiry revocation and advance affected policies. Authentication checks expiry before every action. */
export async function expireTokenOverlaps(env: Env,now: Date) {
  await env.DB.batch([
    env.DB.prepare(`UPDATE namespaces SET policy_revision=policy_revision+1 WHERE EXISTS (
      SELECT 1 FROM tokens t
      WHERE t.tenant_id=namespaces.tenant_id AND t.namespace_id=namespaces.namespace_id
      AND t.revoked_at IS NULL AND t.expires_at<=?)`).bind(now.toISOString()),
    env.DB.prepare(`UPDATE tokens SET revoked_at=expires_at WHERE revoked_at IS NULL AND expires_at<=?`)
      .bind(now.toISOString()),
  ]);
}

const readInput = async (r: Request) => { try { return await r.json(); } catch { throw new CoreError(400,'invalid_input'); } };
export const tokenAdminRoutes = {
  '/admin/tokens/issue': {method:'POST',operation:'token_issue',run:async(e:Env,c:Caller,r:Request,_u:URL,n:Date)=>issueToken(e,c,await readInput(r),n)},
  '/admin/tokens/rotate': {method:'POST',operation:'token_rotate',run:async(e:Env,c:Caller,r:Request,_u:URL,n:Date)=>rotateToken(e,c,await readInput(r),n)},
  '/admin/tokens/revoke': {method:'POST',operation:'token_revoke',run:async(e:Env,c:Caller,r:Request,_u:URL,n:Date)=>revokeToken(e,c,await readInput(r),n)},
  '/admin/tokens/get': {method:'GET',operation:'token_get',run:async(e:Env,c:Caller,_r:Request,u:URL)=>getToken(e,c,u.searchParams.get('token_id')??'')},
};
