import type { Env } from './handler';
import { type Caller, sha256Hex } from './auth';
import { CoreError, PERSONAL_SOURCE_REPOS, type Outcome } from './core';

/** Enumerated policy classes from PRD 6.4, never wildcard resources. */
export const RESOURCE_CLASSES = ['repo', 'document', 'exemplar', 'source_path', 'lesson_collection', 'source_db',
  'upload', 'artifact', 'checkpoint', 'session', 'url', 'deployment', 'deployment_project', 'resource',
  'browser_profile', 'benchmark_run', 'fixture_manifest'] as const;
type ResourceClass = typeof RESOURCE_CLASSES[number];
interface PolicyInput {
  principal_id: string; resource_class: ResourceClass; resource_id: string;
  constraints?: Record<string, string>; reason_code: string; idempotency_key: string;
}
const identifier = (v: unknown): v is string => typeof v === 'string' && /^[A-Za-z0-9][A-Za-z0-9_./:@+-]{0,255}$/.test(v) && !v.includes('..') && !v.includes('*');
const scope = (c: Caller) => [c.tenantId, c.namespaceId];
function admin(c: Caller) {
  if (!c.capabilities.includes('admin') || !c.capabilities.includes('auth:manage')) throw new CoreError(403, 'forbidden');
}
function validate(input: PolicyInput) {
  if (!input || !identifier(input.principal_id) || !RESOURCE_CLASSES.includes(input.resource_class)
    || !identifier(input.resource_id) || !/^[a-z][a-z0-9_]{0,63}$/.test(input.reason_code ?? '')
    || !/^[\w.-]{8,128}$/.test(input.idempotency_key ?? '')) throw new CoreError(400, 'invalid_input');
  const fields = input.constraints ?? {};
  if (!fields || Array.isArray(fields) || typeof fields !== 'object'
    || Object.keys(fields).some(k => !['source_repo', 'purpose', 'path', 'version', 'scheme', 'stable_repo_id'].includes(k))
    || Object.values(fields).some(v => !identifier(v))) throw new CoreError(400, 'invalid_input');
  if (input.resource_class === 'repo' && !PERSONAL_SOURCE_REPOS.includes(input.resource_id)) throw new CoreError(403, 'source_not_allowlisted');
  if (fields.source_repo && !PERSONAL_SOURCE_REPOS.includes(fields.source_repo)) throw new CoreError(403, 'source_not_allowlisted');
  if (input.resource_class === 'url') {
    // A URL policy carries only an origin/path, never credentials, query or fragment.
    let url: URL;
    try { url = new URL(input.resource_id); } catch { throw new CoreError(400, 'invalid_input'); }
    if (url.protocol !== 'https:' || url.username || url.password || url.search || url.hash
      || !url.hostname.includes('.') || /^(localhost|127\.|10\.|192\.168\.|169\.254\.|172\.(1[6-9]|2\d|3[01])\.)/i.test(url.hostname)
      || url.hostname.includes(':')) throw new CoreError(400, 'invalid_input');
  }
}
const encode = (value: Record<string, string>) => JSON.stringify(Object.fromEntries(Object.entries(value).sort(([a], [b]) => a.localeCompare(b))));

/** Current authoritative grants, including retained history, never a positive cache decision. */
export async function resourceAllowed(env: Env, c: Caller, resourceClass: ResourceClass, resourceId: string, observed: Record<string,string> = {}): Promise<boolean> {
  if (!await managedPolicy(env, c)) return true;
  const row = await env.DB.prepare(`SELECT constraints_json FROM resource_allowlist WHERE tenant_id=? AND namespace_id=?
    AND principal_id=? AND resource_class=? AND resource_id=?`).bind(...scope(c), c.principalId, resourceClass, resourceId).first<{constraints_json:string}>();
  if (!row) return false;
  const constraints = JSON.parse(row.constraints_json) as Record<string,string>;
  return Object.entries(constraints).every(([key,value]) => observed[key] === value);
}

export async function managedPolicy(env: Env, c: Caller): Promise<boolean> {
  return Boolean(await env.DB.prepare('SELECT 1 FROM policy_subjects WHERE tenant_id=? AND namespace_id=? AND principal_id=?')
    .bind(...scope(c), c.principalId).first());
}

export async function effectiveSourceRepos(env: Env, c: Caller): Promise<string[]> {
  if (!await managedPolicy(env, c)) return c.sourceRepos.filter(r => PERSONAL_SOURCE_REPOS.includes(r));
  const {results} = await env.DB.prepare(`SELECT resource_id,constraints_json FROM resource_allowlist WHERE tenant_id=? AND namespace_id=?
    AND principal_id=? AND resource_class='repo'`).bind(...scope(c), c.principalId).all<{resource_id:string;constraints_json:string}>();
  return c.sourceRepos.filter(r => PERSONAL_SOURCE_REPOS.includes(r) && results.some(x => x.resource_id === r && Object.entries(JSON.parse(x.constraints_json)).every(([key,value]) => key === 'source_repo' && value === r)));
}

export async function listAllowlist(env: Env, c: Caller, input: {principal_id?: string; resource_class?: ResourceClass} = {}): Promise<Outcome> {
  admin(c);
  if ((input.principal_id !== undefined && !identifier(input.principal_id))
    || (input.resource_class !== undefined && !RESOURCE_CLASSES.includes(input.resource_class))) throw new CoreError(400, 'invalid_input');
  const { results } = await env.DB.prepare(`SELECT principal_id,resource_class,resource_id,constraints_json,created_by,reason_code,created_at
    FROM resource_allowlist WHERE tenant_id=? AND namespace_id=? AND (? IS NULL OR principal_id=?)
    AND (? IS NULL OR resource_class=?) ORDER BY principal_id,resource_class,resource_id LIMIT 1001`)
    .bind(...scope(c), input.principal_id ?? null, input.principal_id ?? null, input.resource_class ?? null, input.resource_class ?? null).all<any>();
  return { body: { entries: results.slice(0, 1000).map(({constraints_json, ...r}: any) => ({...r, constraints: JSON.parse(constraints_json)})), truncated: results.length > 1000 } };
}

export async function allowlistAdmin(env: Env, c: Caller, input: PolicyInput, now: Date, action: 'add'|'remove'): Promise<Outcome> {
  admin(c); validate(input);
  const tool = `allowlist_${action}`, constraints = encode(input.constraints ?? {});
  const requestHash = await sha256Hex(JSON.stringify([input.principal_id, input.resource_class, input.resource_id, constraints, input.reason_code]));
  const prior = await env.DB.prepare('SELECT request_hash,result FROM idempotency WHERE token_id=? AND tool=? AND idempotency_key=?')
    .bind(c.tokenId, tool, input.idempotency_key).first<{request_hash:string;result:string}>();
  if (prior) {
    if (prior.request_hash !== requestHash) throw new CoreError(409, 'idempotency_conflict');
    return {body:{...JSON.parse(prior.result),replayed:true}};
  }
  let ceilingSnapshot: string | null = null;
  // The actor can delegate only an identical or narrower policy entry it currently owns.
  if (action === 'add') {
    const ceiling = await env.DB.prepare(`SELECT constraints_json FROM resource_allowlist WHERE tenant_id=? AND namespace_id=?
      AND principal_id=? AND resource_class=? AND resource_id=?`).bind(...scope(c), c.principalId, input.resource_class, input.resource_id)
      .first<{constraints_json:string}>();
    ceilingSnapshot = ceiling?.constraints_json ?? null;
    const allowed = ceiling ? JSON.parse(ceiling.constraints_json) as Record<string,string> : null;
    if (!allowed || Object.entries(allowed).some(([k,v]) => input.constraints?.[k] !== v)) throw new CoreError(403, 'grant_ceiling_exceeded');
  }
  const revision = await env.DB.prepare('SELECT policy_revision FROM namespaces WHERE tenant_id=? AND namespace_id=?').bind(...scope(c)).first<{policy_revision:number}>();
  if (!revision) throw new CoreError(403,'forbidden');
  const at = now.toISOString();
  const result = {principal_id:input.principal_id,resource_class:input.resource_class,resource_id:input.resource_id,action};
  await env.DB.batch([
    env.DB.prepare(`INSERT INTO control_plane_assertion (value) SELECT CASE WHEN EXISTS (SELECT 1 FROM namespaces WHERE tenant_id=? AND namespace_id=? AND policy_revision=?)
      AND EXISTS (SELECT 1 FROM tokens t WHERE t.token_id=? AND t.tenant_id=? AND t.namespace_id=? AND t.principal_id=? AND t.revoked_at IS NULL AND julianday(t.expires_at)>julianday(?)
        AND EXISTS (SELECT 1 FROM json_each(t.capabilities) WHERE value='admin') AND EXISTS (SELECT 1 FROM json_each(t.capabilities) WHERE value='auth:manage'))
      AND (?='remove' OR EXISTS (SELECT 1 FROM resource_allowlist WHERE tenant_id=? AND namespace_id=? AND principal_id=? AND resource_class=? AND resource_id=? AND constraints_json=?)) THEN 1 ELSE 0 END`)
      .bind(...scope(c),revision.policy_revision,c.tokenId,...scope(c),c.principalId,at,action,...scope(c),c.principalId,input.resource_class,input.resource_id,ceilingSnapshot),
    env.DB.prepare('DELETE FROM control_plane_assertion'),
    env.DB.prepare('INSERT OR IGNORE INTO policy_subjects (tenant_id,namespace_id,principal_id) VALUES (?,?,?)').bind(...scope(c), input.principal_id),
    action === 'add' ? env.DB.prepare(`INSERT INTO resource_allowlist
      (tenant_id,namespace_id,principal_id,resource_class,resource_id,constraints_json,created_by,reason_code,created_at)
      VALUES (?,?,?,?,?,?,?,?,?) ON CONFLICT(tenant_id,namespace_id,principal_id,resource_class,resource_id)
      DO UPDATE SET constraints_json=excluded.constraints_json,created_by=excluded.created_by,reason_code=excluded.reason_code,created_at=excluded.created_at`)
      .bind(...scope(c), input.principal_id, input.resource_class, input.resource_id, constraints, c.principalId, input.reason_code, at)
      : env.DB.prepare(`DELETE FROM resource_allowlist WHERE tenant_id=? AND namespace_id=? AND principal_id=? AND resource_class=? AND resource_id=?`)
        .bind(...scope(c), input.principal_id, input.resource_class, input.resource_id),
    env.DB.prepare('UPDATE namespaces SET policy_revision=policy_revision+1 WHERE tenant_id=? AND namespace_id=?').bind(...scope(c)),
    env.DB.prepare(`INSERT INTO change_events (tenant_id,namespace_id,kind,name,version,change_kind,source_repo,actor_principal_id,created_at)
      VALUES (?,?,'policy',?,(SELECT policy_revision FROM namespaces WHERE tenant_id=? AND namespace_id=?),?,'',?,?)`)
      .bind(...scope(c), input.principal_id, ...scope(c), action === 'add' ? 'updated' : 'deleted', c.principalId, at),
    env.DB.prepare('INSERT INTO outbox (seq) VALUES (last_insert_rowid())'),
    env.DB.prepare('INSERT INTO idempotency VALUES (?,?,?,?,?,?)').bind(c.tokenId, tool, input.idempotency_key, requestHash, JSON.stringify(result), at),
  ]);
  return {body:result,targetId:input.resource_id,audit:{reasonCode:input.reason_code,filterId:input.resource_class}};
}
