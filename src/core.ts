import { resourceAllowed } from './allowlist-admin';
import type { Env } from './handler';
import { type Caller, hmacHex, sha256Hex, constantTimeEqual } from './auth';
import { copyInvalidate, copyGet, copyPut, freshnessStatus, CacheError } from './cache';
import { computeDelta } from './delta';

/** Non-overridable personal-project boundary (PRD 2.6.7 v1 allowlist): only these source repos can be ingested or served. */
export const PERSONAL_SOURCE_REPOS = ['fleet-mcp', 'nexus-office', 'the-tradition-harness', 'kernel-claude', 'renderstate',
  'personalsite', 'llm-bench', 'modelmind', 'modelmind-site', 'drift-station', 'history-chronoscope', 'living-clay']
  .map(name => `ariaxhan/${name}`);
export const MAX_BODY_BYTES = 1024 * 1024; // Design decision for the spike.
const FEED_PAGE = 100; // Design decision.

export class CoreError extends Error {
  constructor(public status: number, public code: string, public detail: Record<string, unknown> = {}) { super(code); }
}
export interface Outcome { body: Record<string, unknown>; status?: number; targetId?: string; size?: number; digest?: string; audit?: { reasonCode?: string; filterId?: string } }

const blobKey = (c: Caller, hash: string) => `${c.tenantId}/${c.namespaceId}/blobs/${hash}`;
const canonical = (v: unknown): string => Array.isArray(v) ? `[${v.map(canonical).join(',')}]`
  : v && typeof v === 'object' ? `{${Object.keys(v).sort().map(k => `${JSON.stringify(k)}:${canonical((v as any)[k])}`).join(',')}}`
  : JSON.stringify(v);

function requireCap(c: Caller, cap: string) {
  if (!c.capabilities.includes(cap)) throw new CoreError(403, 'forbidden');
}
const visible = (c: Caller, repo: string) => PERSONAL_SOURCE_REPOS.includes(repo) && c.sourceRepos.includes(repo);

async function referenceAllowed(env: Env,c: Caller,kind: string,name: string,row: {source_repo:string;source_path:string;version:number}): Promise<boolean> {
  const metadata={source_repo:row.source_repo,path:row.source_path,version:String(row.version)};
  return visible(c,row.source_repo) && await resourceAllowed(env,c,kind === 'exemplar' ? 'exemplar' : 'document',name,metadata)
    && await resourceAllowed(env,c,'source_path',`${row.source_repo}/${row.source_path}`,metadata);
}

async function eventReferenceAllowed(env: Env,c: Caller,event: any): Promise<boolean> {
  const row=await env.DB.prepare('SELECT source_repo,source_path,version FROM versions WHERE tenant_id=? AND namespace_id=? AND kind=? AND name=? AND version=?')
    .bind(c.tenantId,c.namespaceId,event.kind,event.name,event.version).first<any>();
  return !!row && await referenceAllowed(env,c,event.kind,event.name,row);
}

export type ReferenceKind = 'doc' | 'exemplar';
export interface PublishInput {
  kind?: ReferenceKind; name?: string; body: string; change_note: string; expected_version?: number; idempotency_key: string;
  source: { repo: string; commit: string; path: string }; source_observed_at: string;
}
export type DeleteInput = Omit<PublishInput, 'body'>;

function validate(input: PublishInput | DeleteInput, withBody: boolean) {
  const s = input?.source;
  if (input?.kind !== undefined && !['doc', 'exemplar'].includes(input.kind)) throw new CoreError(400, 'invalid_input');
  if (input?.name !== undefined && (typeof input.name !== 'string' || !/^[\w./-]{1,512}$/.test(input.name) || input.name.includes('..'))) throw new CoreError(400, 'invalid_input');
  if ((withBody && typeof (input as PublishInput)?.body !== 'string') || typeof input?.change_note !== 'string' || !input.change_note
    || typeof input.idempotency_key !== 'string' || !/^[\w.-]{8,128}$/.test(input.idempotency_key)
    || !s || typeof s.repo !== 'string' || !/^[a-f0-9]{40}$/.test(s.commit ?? '')
    || typeof s.path !== 'string' || !/^[\w./-]{1,256}$/.test(s.path) || s.path.includes('..')
    || (input.expected_version !== undefined && !Number.isInteger(input.expected_version))
    || Number.isNaN(Date.parse(input.source_observed_at))) throw new CoreError(400, 'invalid_input');
}

export const publishDoc = (env: Env, c: Caller, input: PublishInput, now: Date) => commitVersion(env, c, input, now, 'ref_publish', false);
/** A deletion is a new tombstone version, never an edit or removal (PRD 4.3). */
export const deleteDoc = (env: Env, c: Caller, input: DeleteInput, now: Date) =>
  commitVersion(env, c, { ...input, body: '' }, now, 'ref_delete', true);

async function commitVersion(env: Env, c: Caller, input: PublishInput, now: Date, tool: string, tombstone: boolean): Promise<Outcome> {
  requireCap(c, 'context:publish');
  validate(input, !tombstone);
  const s = input.source;
  if (!await resourceAllowed(env, c, input.kind === 'exemplar' ? 'exemplar' : 'document', input.name ?? `${s.repo}/${s.path}`, {source_repo:s.repo,path:s.path}) || !await resourceAllowed(env, c, 'source_path', `${s.repo}/${s.path}`, {source_repo:s.repo,path:s.path})) throw new CoreError(403, 'forbidden');
  if (!visible(c, s.repo)) throw new CoreError(403, 'source_not_allowlisted');
  const observed = new Date(Math.min(Date.parse(input.source_observed_at), now.getTime())).toISOString();
  const bytes = new TextEncoder().encode(input.body);
  if (bytes.length > MAX_BODY_BYTES) throw new CoreError(413, 'payload_too_large');

  const { idempotency_key, ...request } = input;
  const requestHash = await sha256Hex(canonical(request));
  const prior = await env.DB.prepare('SELECT request_hash, result FROM idempotency WHERE token_id = ? AND tool = ? AND idempotency_key = ?')
    .bind(c.tokenId, tool, idempotency_key).first<{ request_hash: string; result: string }>();
  if (prior) {
    if (prior.request_hash !== requestHash) throw new CoreError(409, 'idempotency_conflict');
    return { body: { ...JSON.parse(prior.result), replayed: true } };
  }

  const resourceKind = input.kind ?? 'doc';
  const name = input.name ?? `${s.repo}/${s.path}`;
  const hash = await sha256Hex(bytes);
  const current = await env.DB.prepare(`SELECT r.current_version AS v, x.content_hash AS h, x.status AS status, x.source_repo AS source_repo FROM resources r
    JOIN versions x ON x.tenant_id = r.tenant_id AND x.namespace_id = r.namespace_id AND x.kind = r.kind
      AND x.name = r.name AND x.version = r.current_version
    WHERE r.tenant_id = ? AND r.namespace_id = ? AND r.kind = ? AND r.name = ?`)
    .bind(c.tenantId, c.namespaceId, resourceKind, name).first<{ v: number; h: string; status: string; source_repo: string }>();
  if (current && !visible(c, current.source_repo)) throw new CoreError(404, 'not_found');
  // Optimistic concurrency (PRD 7.5.6): the caller names the version it read; a mismatch is never a lost update.
  if ((current?.v ?? undefined) !== input.expected_version)
    throw new CoreError(409, 'version_conflict', { current_version: current?.v ?? null });
  if (tombstone && (!current || current.status === 'deleted')) throw new CoreError(404, 'not_found');
  if (!tombstone && current && current.status === 'active' && current.h === hash) {
    const result = { name, version: current.v, content_hash: hash, unchanged: true };
    await env.DB.prepare('INSERT OR IGNORE INTO idempotency VALUES (?, ?, ?, ?, ?, ?)')
      .bind(c.tokenId, tool, idempotency_key, requestHash, JSON.stringify(result), now.toISOString()).run();
    const receipt = await env.DB.prepare('SELECT request_hash, result FROM idempotency WHERE token_id = ? AND tool = ? AND idempotency_key = ?')
      .bind(c.tokenId, tool, idempotency_key).first<{ request_hash: string; result: string }>();
    if (!receipt || receipt.request_hash !== requestHash) throw new CoreError(409, 'idempotency_conflict');
    return { body: JSON.parse(receipt.result), targetId: name };
  }

  // Content-addressed body first (idempotent by hash), then one atomic D1 batch.
  await env.BLOBS.put(blobKey(c, hash), bytes, { sha256: hash });
  const version = (current?.v ?? 0) + 1;
  const at = now.toISOString();
  const kind = tombstone ? 'deleted' : current ? 'updated' : 'created';
  try {
    await env.DB.batch([
      env.DB.prepare(`INSERT OR IGNORE INTO blobs VALUES (?, ?, ?, ?, ?, ?)`)
        .bind(c.tenantId, c.namespaceId, hash, bytes.length, c.principalId, at),
      env.DB.prepare(`INSERT INTO versions VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`)
        .bind(c.tenantId, c.namespaceId, resourceKind, name, version, hash, bytes.length, tombstone ? 'deleted' : 'active', input.change_note,
          s.repo, s.commit, s.path, observed, at, c.principalId),
      env.DB.prepare(`INSERT INTO resources VALUES (?, ?, ?, ?, ?, ?)
        ON CONFLICT DO UPDATE SET current_version = excluded.current_version`)
        .bind(c.tenantId, c.namespaceId, resourceKind, name, version, c.principalId),
      env.DB.prepare(`INSERT INTO change_events (tenant_id, namespace_id, kind, name, version, change_kind, source_repo, actor_principal_id, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)`).bind(c.tenantId, c.namespaceId, resourceKind, name, version, kind, s.repo, c.principalId, at),
      env.DB.prepare(`INSERT INTO outbox (seq) VALUES (last_insert_rowid())`),
      env.DB.prepare(`INSERT INTO idempotency VALUES (?, ?, ?, ?,
        json_object('name', ?, 'version', ?, 'content_hash', ?, 'change_feed_seq', (SELECT MAX(seq) FROM change_events)), ?)`)
        .bind(c.tokenId, tool, idempotency_key, requestHash, name, version, hash, at),
    ]);
  } catch (error) {
    // A concurrent writer took this version (primary key) or key; the batch rolled back whole.
    const raced = await env.DB.prepare('SELECT request_hash, result FROM idempotency WHERE token_id = ? AND tool = ? AND idempotency_key = ?')
      .bind(c.tokenId, tool, idempotency_key).first<{ request_hash: string; result: string }>();
    if (raced && raced.request_hash === requestHash) return { body: { ...JSON.parse(raced.result), replayed: true } };
    void error;
    throw new CoreError(409, 'version_conflict');
  }
  // Delivery failure never fails a committed write: the outbox retries until acknowledged.
  await applyOutbox(env, c, now).catch(() => {});
  const stored = await env.DB.prepare('SELECT result FROM idempotency WHERE token_id = ? AND tool = ? AND idempotency_key = ?')
    .bind(c.tokenId, tool, idempotency_key).first<{ result: string }>();
  return { body: JSON.parse(stored!.result), status: 201, targetId: name, size: bytes.length, digest: hash };
}

export const OUTBOX_BATCH = 20; // Design decision.
export const OUTBOX_BACKOFF_BASE_S = 2, OUTBOX_BACKOFF_CAP_S = 300; // Design decisions.

/**
 * Applies committed change events to disposable copies and evictions. An event stays pending until it succeeds:
 * a failure records attempts and a backoff time and never blocks later events, so a crash or outage delays
 * delivery and never loses it (PRD 7.5.5). Idempotent by sequence number.
 */
export async function applyOutbox(env: Env, c: Caller, now: Date): Promise<{ applied: number; failed: number }> {
  const { results } = await env.DB.prepare(`SELECT o.seq, o.attempts, e.kind, e.name, e.change_kind, v.content_hash, v.status FROM outbox o
    JOIN change_events e ON e.seq = o.seq
    LEFT JOIN versions v ON v.tenant_id = e.tenant_id AND v.namespace_id = e.namespace_id AND v.kind = e.kind
      AND v.name = e.name AND v.version = e.version
    WHERE o.applied_at IS NULL AND (o.next_attempt_at IS NULL OR o.next_attempt_at <= ?)
      AND e.tenant_id = ? AND e.namespace_id = ? ORDER BY o.seq LIMIT ?`)
    .bind(now.toISOString(), c.tenantId, c.namespaceId, OUTBOX_BATCH).all<any>();
  let applied = 0, failed = 0;
  for (const row of results) {
    try {
      if (['token', 'policy', 'sync'].includes(row.kind)) {
        // These decisions are read from D1 on every request, never cached positively.
        await env.DB.prepare('UPDATE outbox SET applied_at = ?, last_error = NULL WHERE seq = ?').bind(now.toISOString(), row.seq).run();
        applied++; continue;
      }
      if (row.kind === 'fleet_event' || row.kind === 'connector_job') {
        if (!env.FLEET_WAIT) throw new Error('wait_unavailable');
        const name = JSON.stringify([c.tenantId, c.namespaceId]);
        const response = await env.FLEET_WAIT.get(env.FLEET_WAIT.idFromName(name)).fetch('https://wait/notify', {
          method: 'POST', body: JSON.stringify({ seq: row.seq }),
        });
        if (!response.ok) throw new Error('wait_notification_failed');
      } else {
        // Pointer-derived copies are evicted on every change (write-through); bodies are immutable by hash.
        await copyInvalidate(env, c, 'doc_body', `${row.kind}/${row.name}/delta/`);
        if (row.change_kind !== 'deleted') {
          const obj = await env.BLOBS.get(blobKey(c, row.content_hash));
          if (!obj) throw new Error('blob_missing');
          await env.CACHE.put(blobKey(c, row.content_hash), await obj.arrayBuffer());
        }
      }
      await env.DB.prepare('UPDATE outbox SET applied_at = ?, last_error = NULL WHERE seq = ?').bind(now.toISOString(), row.seq).run();
      applied++;
    } catch (e) {
      const attempts = row.attempts + 1;
      const wait = Math.min(OUTBOX_BACKOFF_CAP_S, OUTBOX_BACKOFF_BASE_S ** Math.min(attempts, 16));
      await env.DB.prepare('UPDATE outbox SET attempts = ?, next_attempt_at = ?, last_error = ? WHERE seq = ?')
        .bind(attempts, new Date(now.getTime() + wait * 1000).toISOString(), (e instanceof Error && ['kv_down', 'blob_missing'].includes(e.message) ? e.message : 'copy_delivery_failed'), row.seq).run();
      failed++;
    }
  }
  return { applied, failed };
}

/** Scheduled recovery: drains every scope's pending outbox, including events whose writer crashed after commit. */
export async function recoverOutbox(env: Env, now: Date): Promise<{ applied: number; failed: number }> {
  const { results } = await env.DB.prepare(`SELECT DISTINCT e.tenant_id, e.namespace_id FROM outbox o JOIN change_events e ON e.seq = o.seq
    WHERE o.applied_at IS NULL`).all<{ tenant_id: string; namespace_id: string }>();
  const total = { applied: 0, failed: 0 };
  for (const r of results) {
    const out = await applyOutbox(env, { tenantId: r.tenant_id, namespaceId: r.namespace_id } as Caller, now);
    total.applied += out.applied; total.failed += out.failed;
  }
  return total;
}

/** Idempotency keys are kept at least as long as the longest caller retry window (PRD 4.6); design decision: 30 days. */
export const IDEMPOTENCY_RETENTION_DAYS = 30;
export async function pruneIdempotency(env: Env, now: Date): Promise<void> {
  await env.DB.prepare('DELETE FROM idempotency WHERE created_at < ?')
    .bind(new Date(now.getTime() - IDEMPOTENCY_RETENTION_DAYS * 86400_000).toISOString()).run();
}

export interface ReadParams {
  name: string | null; version: string | null; since_version: string | null;
  max_age_s: string | null; allow_stale: string | null; consistency: string | null;
}

export async function getDoc(env: Env, c: Caller, p: ReadParams, now: Date, kind: ReferenceKind = 'doc'): Promise<Outcome> {
  requireCap(c, 'context:read');
  const consistency = p.consistency ?? 'cached';
  const int = (v: string | null) => v === null ? null : /^\d{1,9}$/.test(v) ? Number(v) : NaN;
  const version = int(p.version), since = int(p.since_version), maxAge = int(p.max_age_s);
  if (!p.name || ![version, since, maxAge].every(v => v === null || Number.isInteger(v))
    || !['cached', 'validated', 'strong'].includes(consistency) || ![null, 'true', 'false'].includes(p.allow_stale))
    throw new CoreError(400, 'invalid_input');
  // Authoritative D1 read of the pointer and the version row; never a KV pointer.
  const row = await env.DB.prepare(`SELECT v.*, r.current_version FROM resources r JOIN versions v
    ON v.tenant_id = r.tenant_id AND v.namespace_id = r.namespace_id AND v.kind = r.kind AND v.name = r.name
    WHERE r.tenant_id = ? AND r.namespace_id = ? AND r.kind = ? AND r.name = ? AND v.version = COALESCE(?, r.current_version)`)
    .bind(c.tenantId, c.namespaceId, kind, p.name, version).first<Record<string, any>>();
  if (!row || !visible(c, row.source_repo) || !await resourceAllowed(env, c, kind === 'doc' ? 'document' : 'exemplar', p.name, {source_repo:row.source_repo,path:row.source_path,version:String(row.version)}) || !await resourceAllowed(env,c,'source_path',`${row.source_repo}/${row.source_path}`,{source_repo:row.source_repo,path:row.source_path,version:String(row.version)})) throw new CoreError(404, 'not_found');
  if (row.status === 'deleted') throw new CoreError(410, 'deleted', { current_version: row.current_version });
  const validatedAt = new Date().toISOString();

  let cacheStatus = 'miss';
  try { if (freshnessStatus(row.source_observed_at, now, { maxAgeS: maxAge, allowStale: p.allow_stale === 'true' }) === 'stale') cacheStatus = 'stale'; }
  catch (e) { if (e instanceof CacheError) throw new CoreError(e.status, e.code, e.detail); throw e; }
  const meta = (status: string, source: string) => ({
    content_hash: row.content_hash, version: row.version, cache_status: status,
    served_at: new Date().toISOString(), source_observed_at: row.source_observed_at,
    last_validated_at: validatedAt, computed_at: row.created_at, source,
  });
  const head = { name: row.name, kind, current_version: row.current_version, change_note: row.change_note,
    created_at: row.created_at, provenance: { repo: row.source_repo, commit: row.source_commit, path: row.source_path } };
  if (since !== null && since === row.version)
    return { body: { ...head, unchanged: true, meta: meta(cacheStatus === 'stale' ? 'stale' : 'hit', 'd1') }, targetId: row.name, digest: row.content_hash };

  const key = blobKey(c, row.content_hash);
  let deltaNote: Record<string, unknown> = {};
  if (since !== null) {
    // Delta engine: the caller holds `since`; answer with the diff when it is smaller than the body (PRD 7.2).
    const d = await versionDelta(env, c, row.name, since, row.version, now, consistency !== 'strong', kind);
    if (d && d.delta.unified_diff.length < row.size) return { body: { ...head, delta: d.delta, meta: meta(cacheStatus, d.source) },
      targetId: row.name, size: d.delta.unified_diff.length, digest: row.content_hash };
    deltaNote = { delta_skipped: d ? 'diff_not_smaller_than_body' : 'unavailable' };
  }
  let bytes: ArrayBuffer | null = null, source = 'r2';
  if (consistency !== 'strong') {
    bytes = await env.CACHE.get(key, 'arrayBuffer').catch(() => null);
    if (bytes) { source = 'kv'; if (cacheStatus !== 'stale') cacheStatus = 'hit'; }
  } else if (cacheStatus !== 'stale') cacheStatus = 'bypass';
  if (!bytes) {
    const obj = await env.BLOBS.get(key);
    if (!obj) throw new CoreError(503, 'store_unavailable');
    bytes = await obj.arrayBuffer();
    // A disposable copy that cannot be written costs latency, never correctness.
    if (consistency !== 'strong') await env.CACHE.put(key, bytes).catch(() => {});
  }
  // Content addressing is verified on every serve, so a corrupt copy is never returned.
  if (!constantTimeEqual(await sha256Hex(new Uint8Array(bytes)), row.content_hash)) {
    if (source === 'kv') await env.CACHE.delete(key);
    throw new CoreError(503, 'integrity_failure');
  }
  return { body: { ...head, ...deltaNote, body: new TextDecoder().decode(bytes), meta: meta(cacheStatus, source) },
    targetId: row.name, size: bytes.byteLength, digest: row.content_hash };
}

async function versionBody(env: Env, c: Caller, name: string, version: number, kind: ReferenceKind): Promise<string | null> {
  const v = await env.DB.prepare(`SELECT content_hash, status, source_repo, source_path FROM versions WHERE tenant_id = ? AND namespace_id = ? AND kind = ? AND name = ? AND version = ?`)
    .bind(c.tenantId, c.namespaceId, kind, name, version).first<{ content_hash: string; status: string; source_repo: string; source_path: string }>();
  if (!v || v.status !== 'active' || !await referenceAllowed(env,c,kind,name,{...v,version})) return null;
  const obj = await env.BLOBS.get(blobKey(c, v.content_hash));
  if (!obj) return null;
  const bytes = await obj.arrayBuffer();
  if (!constantTimeEqual(await sha256Hex(new Uint8Array(bytes)), v.content_hash)) throw new CoreError(503, 'integrity_failure');
  return new TextDecoder().decode(bytes);
}

/** Delta between two immutable versions; the result is immutable too, so the copy is cached until the outbox evicts it. */
async function versionDelta(env: Env, c: Caller, name: string, from: number, to: number, now: Date, useCopy: boolean, kind: ReferenceKind) {
  const key = `${kind}/${name}/delta/${from}/${to}`;
  for (const version of [from,to]) {
    const source = await env.DB.prepare('SELECT source_repo, source_path, version FROM versions WHERE tenant_id = ? AND namespace_id = ? AND kind = ? AND name = ? AND version = ?')
      .bind(c.tenantId,c.namespaceId,kind,name,version).first<any>();
    if (!source || !await referenceAllowed(env,c,kind,name,source)) return null;
  }
  if (useCopy) {
    const hit = await copyGet<ReturnType<typeof computeDelta>>(env, c, 'doc_body', key, now);
    if (hit) return { delta: hit, source: 'kv' };
  }
  const [a, b] = [await versionBody(env, c, name, from, kind), await versionBody(env, c, name, to, kind)];
  if (a === null || b === null) return null;
  const textDelta = computeDelta(a, b, from, to);
  const delta = textDelta && { ...textDelta, ...jsonFieldDelta(a, b) };
  if (!delta) return null;
  if (useCopy) await copyPut(env, c, 'doc_body', key, delta, now);
  return { delta, source: 'r2' };
}

/** Full version history including tombstones; versions are never pruned (PRD 4.6). */
export async function docHistory(env: Env, c: Caller, name: string | null, now: Date): Promise<Outcome> {
  requireCap(c, 'context:read');
  if (!name) throw new CoreError(400, 'invalid_input');
  const { results } = await env.DB.prepare(`SELECT version, content_hash, size, status, change_note, source_repo, source_path, source_commit, created_at
    FROM versions WHERE tenant_id = ? AND namespace_id = ? AND kind = 'doc' AND name = ? ORDER BY version`).bind(c.tenantId, c.namespaceId, name).all<any>();
  const rows = (await Promise.all(results.map(async r => visible(c,r.source_repo) && await resourceAllowed(env,c,'document',name,{source_repo:r.source_repo,path:r.source_path,version:String(r.version)}) && await resourceAllowed(env,c,'source_path',`${r.source_repo}/${r.source_path}`,{source_repo:r.source_repo,path:r.source_path,version:String(r.version)}) ? r : null))).filter(Boolean);
  if (!rows.length) throw new CoreError(404, 'not_found');
  return { body: { name, versions: rows.map(({ source_repo, ...r }) => r), meta: { served_at: now.toISOString(), source: 'd1', cache_status: 'bypass' } }, targetId: name };
}

async function cursorFor(env: Env, c: Caller, seq: number): Promise<string> {
  const payload = btoa(JSON.stringify([seq, c.tenantId, c.namespaceId, c.principalId, c.policyRevision, [...c.sourceRepos].sort()]))
    .replace(/=+$/, '').replace(/\+/g, '-').replace(/\//g, '_');
  return `${payload}.${(await hmacHex(env.TOKEN_HMAC_KEY!, `cursor:${payload}`)).slice(0, 32)}`;
}
async function cursorSeq(env: Env, c: Caller, cursor: string): Promise<number> {
  const [payload, mac] = cursor.split('.');
  if (!payload || !mac || !constantTimeEqual((await hmacHex(env.TOKEN_HMAC_KEY!, `cursor:${payload}`)).slice(0, 32), mac))
    throw new CoreError(400, 'invalid_cursor');
  const v = JSON.parse(atob(payload.replace(/-/g, '+').replace(/_/g, '/')));
  // Cursor scope binds tenant, namespace, principal, policy revision and filter.
  if (cursor !== await cursorFor(env, c, v[0])) throw new CoreError(400, 'invalid_cursor');
  return v[0];
}

export async function changes(env: Env, c: Caller, cursor: string | null, now: Date): Promise<Outcome> {
  requireCap(c, 'context:read');
  const from = cursor ? await cursorSeq(env, c, cursor) : null;
  const scope = [c.tenantId, c.namespaceId];
  if (from === null) {
    const headRow = await env.DB.prepare('SELECT COALESCE(MAX(seq), 0) AS s FROM change_events WHERE tenant_id = ? AND namespace_id = ?')
      .bind(...scope).first<{ s: number }>();
    const { results } = await env.DB.prepare(`SELECT r.kind, r.name, r.current_version AS version, v.content_hash, v.source_repo, v.source_path FROM resources r
      JOIN versions v ON v.tenant_id = r.tenant_id AND v.namespace_id = r.namespace_id AND v.kind = r.kind
        AND v.name = r.name AND v.version = r.current_version
      WHERE r.tenant_id = ? AND r.namespace_id = ? AND v.status = 'active' ORDER BY r.name`).bind(...scope).all<any>();
    return { body: { bootstrap: true, resources: (await Promise.all(results.map(async r => visible(c, r.source_repo) && await resourceAllowed(env, c, r.kind === 'exemplar' ? 'exemplar' : 'document', r.name,{source_repo:r.source_repo,path:r.source_path,version:String(r.version)}) && await resourceAllowed(env,c,'source_path',`${r.source_repo}/${r.source_path}`,{source_repo:r.source_repo,path:r.source_path,version:String(r.version)}) ? r : null))).filter(Boolean).map(({ source_repo, ...r }) => r),
      next_cursor: await cursorFor(env, c, headRow!.s), meta: { served_at: now.toISOString(), source: 'd1', cache_status: 'bypass' } } };
  }
  const bounds = await env.DB.prepare('SELECT COALESCE(MIN(seq), 0) AS lo, COALESCE(MAX(seq), 0) AS hi FROM change_events WHERE tenant_id = ? AND namespace_id = ?')
    .bind(...scope).first<{ lo: number; hi: number }>();
  if (from > bounds!.hi) throw new CoreError(400, 'invalid_cursor');
  // A cursor older than the retained window is never answered with a silently partial delta (PRD 3).
  if (bounds!.lo > 1 && from < bounds!.lo - 1) throw new CoreError(410, 'cursor_expired', { next_cursor: await cursorFor(env, c, bounds!.hi) });
  const { results } = await env.DB.prepare(`SELECT seq, kind, name, version, change_kind, source_repo, created_at, source_observed_at FROM change_events
    WHERE tenant_id = ? AND namespace_id = ? AND seq > ? AND kind NOT IN ('token','policy','sync') ORDER BY seq LIMIT ?`).bind(...scope, from, FEED_PAGE).all<any>();
  const last = results.length ? results[results.length - 1].seq : from;
  const events = (await Promise.all(results.map(async e => visible(c, e.source_repo) && (!['issue','pr'].includes(e.kind) || c.capabilities.includes('issue:read')) && (!['brief','run'].includes(e.kind) || c.capabilities.includes('brief:read')) && (!['doc','exemplar'].includes(e.kind) || await eventReferenceAllowed(env,c,e)) ? e : null))).filter(Boolean)
    .map(({ seq, source_repo, source_observed_at, ...e }) => source_observed_at ? { ...e, source_observed_at } : e);
  return { body: { events, unchanged: events.length === 0, has_more: results.length === FEED_PAGE,
    next_cursor: await cursorFor(env, c, last), meta: { served_at: now.toISOString(), source: 'd1', cache_status: 'bypass' } } };
}

/** Lists current active references from the caller's permitted personal sources. */
export async function listReferences(env: Env, c: Caller, kind: ReferenceKind, prefix: string | null, limit: number, now: Date): Promise<Outcome> {
  requireCap(c, 'context:read');
  if (!Number.isInteger(limit) || limit < 1 || limit > 100 || (prefix !== null && prefix.length > 512)) throw new CoreError(400, 'invalid_input');
  const repos = c.sourceRepos.filter(repo => PERSONAL_SOURCE_REPOS.includes(repo));
  if (!repos.length) return { body: { resources: [] } };
  const { results } = await env.DB.prepare(`SELECT r.name, r.current_version AS version, v.content_hash, v.size, v.source_repo, v.source_path, v.created_at AS updated_at
    FROM resources r JOIN versions v ON v.tenant_id = r.tenant_id AND v.namespace_id = r.namespace_id
      AND v.kind = r.kind AND v.name = r.name AND v.version = r.current_version
    WHERE r.tenant_id = ? AND r.namespace_id = ? AND r.kind = ? AND v.status = 'active'
      AND v.source_repo IN (${repos.map(() => '?').join(',')}) AND substr(r.name, 1, length(?)) = ? ORDER BY r.name LIMIT ?`)
    .bind(c.tenantId, c.namespaceId, kind, ...repos, prefix ?? '', prefix ?? '', limit).all<any>();
  const permitted = (await Promise.all(results.map(async r => await referenceAllowed(env,c,kind,r.name,r) ? r : null))).filter(Boolean)
    .map(({source_repo,source_path,...r}) => r);
  return { body: { resources: permitted, meta: { served_at: now.toISOString(), source: 'd1', cache_status: 'bypass' } } };
}

/** Explicit diff always returns a delta when the bounded shared engine can compute it. */
export async function referenceWhatChanged(env: Env, c: Caller, kind: ReferenceKind, name: string | null, since: string | null, now: Date): Promise<Outcome> {
  if (since === null || !/^[1-9]\d{0,8}$/.test(since)) throw new CoreError(400, 'invalid_input');
  const current = await getDoc(env, c, { name, version: null, since_version: null, max_age_s: null, allow_stale: null, consistency: 'strong' }, now, kind);
  const to = (current.body.meta as { version: number }).version;
  const from = Number(since);
  if (from > to) throw new CoreError(400, 'invalid_input');
  const delta = await versionDelta(env, c, name!, from, to, now, true, kind);
  if (!delta) throw new CoreError(409, 'delta_unavailable');
  return { body: { name, kind, ...delta.delta, meta: current.body.meta }, targetId: name! };
}

/** JSON resources include field changes alongside the lossless text delta. */
function jsonFieldDelta(a: string, b: string): Record<string, unknown> {
  let before: unknown, after: unknown;
  try { before = JSON.parse(a); after = JSON.parse(b); } catch { return {}; }
  const fields: Record<string, unknown>[] = [];
  const visit = (x: unknown, y: unknown, path: string) => {
    if (canonical(x) === canonical(y)) return;
    if (x && y && typeof x === 'object' && typeof y === 'object' && !Array.isArray(x) && !Array.isArray(y)) {
      for (const key of new Set([...Object.keys(x), ...Object.keys(y)]))
        visit((x as any)[key], (y as any)[key], `${path}/${key.replace(/~/g, '~0').replace(/\//g, '~1')}`);
    } else fields.push({ path, ...(x !== undefined ? { before: x } : {}), ...(y !== undefined ? { after: y } : {}),
      operation: x === undefined ? 'add' : y === undefined ? 'remove' : 'replace' });
  };
  visit(before, after, '');
  return { field_changes: fields };
}
