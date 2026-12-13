import type { Env } from './handler';
import type { Caller } from './auth';
import { sha256Hex } from './auth';

/** Per-class freshness TTLs in seconds, PRD 4.5. Values are the PRD design decisions, not measurements. null = immutable. */
export const CACHE_TTL_S = {
  doc_body: null, recall_query: 300, issue_body: 60, issue_list: 60, flight_state: 10,
  deploy_status: 30, deploy_failed: 300, live_check: 60, credential_liveness: 0,
} as const;
export type CacheClass = keyof typeof CACHE_TTL_S;
const KV_MIN_TTL_S = 60; // Cloudflare KV rejects shorter expirations; the envelope enforces the real TTL.

export class CacheError extends Error {
  constructor(public status: number, public code: string, public detail: Record<string, unknown> = {}) { super(code); }
}

/** Identity components required per result class (PRD 7.5.1). A missing component is a miss, never a wildcard. */
export const IDENTITY_FIELDS: Record<string, string[]> = {
  pure_byte_check: ['input_hash', 'check_name', 'check_version', 'config_hash', 'runtime'],
  workspace_check: ['suite', 'suite_version', 'tree_hash', 'lockfile_hash', 'runtime', 'environment'],
  live_probe: ['probe', 'probe_version', 'target', 'environment'],
  render: ['url', 'final_url', 'viewport', 'state_profile', 'renderer_version', 'readiness_rule', 'normalization_version', 'full_page'],
  versioned_body: ['content_hash'],
};

export const canonical = (v: unknown): string => Array.isArray(v) ? `[${v.map(canonical).join(',')}]`
  : v && typeof v === 'object' ? `{${Object.keys(v).sort().map(k => `${JSON.stringify(k)}:${canonical((v as any)[k])}`).join(',')}}`
  : JSON.stringify(v);

/** SHA-256 of the canonical identity record, or null when any required component is absent (a miss). */
export async function identityHash(resultClass: string, identity: Record<string, unknown>): Promise<string | null> {
  const fields = IDENTITY_FIELDS[resultClass];
  if (!fields) return null;
  for (const f of fields) if (identity[f] === undefined || identity[f] === null || identity[f] === '') return null;
  const subset = Object.fromEntries(fields.map(f => [f, identity[f]]));
  return sha256Hex(canonical({ class: resultClass, ...subset }));
}

export interface FreshnessRequest { maxAgeS?: number | null; allowStale?: boolean; defaultTtlS?: number | null }
/** Enforces caller freshness (PRD 7.5.3). Returns 'fresh' or 'stale'; throws freshness_unmet, never a silent downgrade. */
export function freshnessStatus(observedAt: string, now: Date, req: FreshnessRequest): 'fresh' | 'stale' {
  const limit = req.maxAgeS ?? req.defaultTtlS ?? null;
  if (limit === null) return 'fresh';
  const age = (now.getTime() - Date.parse(observedAt)) / 1000;
  if (age <= limit) return 'fresh';
  if (req.allowStale) return 'stale';
  throw new CacheError(409, 'freshness_unmet', { source_observed_at: observedAt, reason: 'source_observation_older_than_max_age' });
}

const scopeKey = (c: Caller, cls: CacheClass, key: string) => `copy/${c.tenantId}/${c.namespaceId}/${cls}/${key}`;

/** Disposable KV copy with a TTL envelope. Losing every copy loses latency, never history (PRD 7.5.4). */
export async function copyPut(env: Env, c: Caller, cls: CacheClass, key: string, value: unknown, now: Date): Promise<void> {
  const ttl = CACHE_TTL_S[cls];
  if (ttl === 0) return; // Never cached.
  const envelope = JSON.stringify({ expires_at: ttl === null ? null : now.getTime() + ttl * 1000, value });
  await (env.CACHE as any).put(scopeKey(c, cls, key), envelope, ttl === null ? undefined : { expirationTtl: Math.max(ttl, KV_MIN_TTL_S) });
}
export async function copyGet<T = unknown>(env: Env, c: Caller, cls: CacheClass, key: string, now: Date): Promise<T | null> {
  if (CACHE_TTL_S[cls] === 0) return null;
  const raw = await env.CACHE.get(scopeKey(c, cls, key), 'text');
  if (!raw) return null;
  const e = JSON.parse(raw) as { expires_at: number | null; value: T };
  if (e.expires_at !== null && e.expires_at <= now.getTime()) { await env.CACHE.delete(scopeKey(c, cls, key)); return null; }
  return e.value;
}
/** Invalidation: evict every copy of a class whose key starts with prefix (write-through on change events). */
export async function copyInvalidate(env: Env, c: Caller, cls: CacheClass, prefix: string): Promise<number> {
  const base = scopeKey(c, cls, prefix);
  const listed = await (env.CACHE as any).list({ prefix: base });
  for (const k of listed.keys as { name: string }[]) await env.CACHE.delete(k.name);
  return listed.keys.length;
}

/** Monotonic fencing token for a scope, allocated in D1. */
async function nextFence(env: Env, scope: string): Promise<number> {
  await env.DB.prepare(`INSERT INTO fences (scope, token) VALUES (?, 1) ON CONFLICT(scope) DO UPDATE SET token = token + 1`).bind(scope).run();
  return (await env.DB.prepare('SELECT token FROM fences WHERE scope = ?').bind(scope).first<{ token: number }>())!.token;
}
export async function currentFence(env: Env, scope: string): Promise<number> {
  return (await env.DB.prepare('SELECT token FROM fences WHERE scope = ?').bind(scope).first<{ token: number }>())?.token ?? 0;
}
/** Rejects a write whose fencing token is older than the current one (PRD 7.5.6). */
export async function assertFence(env: Env, scope: string, token: number): Promise<void> {
  if (!Number.isInteger(token) || token < await currentFence(env, scope)) throw new CacheError(409, 'stale_fence', { scope });
}

export interface Lease { fence: number; leader: boolean; holder: string }
/** Single-flight lease per identity: first caller leads; others get leader=false until expiry. Lease rows live in D1. */
export async function acquireLease(env: Env, c: Caller, hash: string, holder: string, ttlMs: number, now: Date): Promise<Lease> {
  const row = await env.DB.prepare('SELECT holder, fence, expires_at FROM cache_leases WHERE tenant_id = ? AND namespace_id = ? AND identity_hash = ?')
    .bind(c.tenantId, c.namespaceId, hash).first<{ holder: string; fence: number; expires_at: string }>();
  if (row && Date.parse(row.expires_at) > now.getTime() && row.holder !== holder) return { fence: row.fence, leader: false, holder: row.holder };
  const fence = await nextFence(env, `lease/${c.tenantId}/${c.namespaceId}/${hash}`);
  await env.DB.prepare(`INSERT INTO cache_leases VALUES (?, ?, ?, ?, ?, ?)
    ON CONFLICT(tenant_id, namespace_id, identity_hash) DO UPDATE SET holder = excluded.holder, fence = excluded.fence, expires_at = excluded.expires_at`)
    .bind(c.tenantId, c.namespaceId, hash, holder, fence, new Date(now.getTime() + ttlMs).toISOString()).run();
  return { fence, leader: true, holder };
}
export async function releaseLease(env: Env, c: Caller, hash: string, holder: string): Promise<void> {
  await env.DB.prepare('DELETE FROM cache_leases WHERE tenant_id = ? AND namespace_id = ? AND identity_hash = ? AND holder = ?')
    .bind(c.tenantId, c.namespaceId, hash, holder).run();
}

export interface Stored { run_id: string; identity_hash: string; result: unknown; computed_at: string; source_observed_at: string;
  last_validated_at: string; cache_status: 'hit' | 'miss' | 'stale' }

/** Look up a stored computed result by complete identity under the caller's freshness bound. */
export async function lookupResult(env: Env, c: Caller, resultClass: string, identity: Record<string, unknown>,
  req: FreshnessRequest, now: Date): Promise<Stored | null> {
  const hash = await identityHash(resultClass, identity);
  if (!hash) return null;
  const row = await env.DB.prepare(`SELECT * FROM computed_results WHERE tenant_id = ? AND namespace_id = ? AND identity_hash = ?
    ORDER BY computed_at DESC, rowid DESC LIMIT 1`).bind(c.tenantId, c.namespaceId, hash).first<Record<string, any>>();
  if (!row) return null;
  const status = freshnessStatus(row.source_observed_at, now, req);
  return { run_id: row.run_id, identity_hash: hash, result: JSON.parse(row.result), computed_at: row.computed_at,
    source_observed_at: row.source_observed_at, last_validated_at: row.last_validated_at, cache_status: status === 'fresh' ? 'hit' : 'stale' };
}

/** Store a computed result; `force` always writes a distinct record and never hides the earlier one. */
export async function storeResult(env: Env, c: Caller, resultClass: string, identity: Record<string, unknown>,
  result: unknown, observedAt: string, now: Date, opts: { force?: boolean; fence?: { scope: string; token: number } } = {}): Promise<Stored> {
  const hash = await identityHash(resultClass, identity);
  if (!hash) throw new CacheError(400, 'incomplete_identity', { class: resultClass });
  if (opts.fence) await assertFence(env, opts.fence.scope, opts.fence.token);
  const runId = crypto.randomUUID(), at = now.toISOString();
  await env.DB.prepare('INSERT INTO computed_results VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)')
    .bind(runId, c.tenantId, c.namespaceId, resultClass, hash, JSON.stringify(identity), JSON.stringify(result), opts.force ? 1 : 0, at, observedAt, at).run();
  return { run_id: runId, identity_hash: hash, result, computed_at: at, source_observed_at: observedAt, last_validated_at: at, cache_status: 'miss' };
}
