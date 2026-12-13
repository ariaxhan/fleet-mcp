import type { Env } from './handler';
import { sha256Hex, type Caller } from './auth';
import { CoreError, PERSONAL_SOURCE_REPOS, type Outcome } from './core';
import { reconcile } from './issues';
import { reconcilePulls } from './pulls';
import { syncRecall } from './recall';
import { SOURCE_DB, REPO, scope } from './recall-store';
import { resourceAllowed } from './allowlist-admin';

/** Recovery trigger reuses the same durable coverage and snapshot paths as normal sync. */
async function executeSync(env: Env, c: Caller, input: any, target: string | null, now: Date): Promise<Outcome> {
  if (!c.capabilities.includes('admin')) throw new CoreError(403, 'forbidden');
  if (target !== 'github' && target !== 'agentdb') throw new CoreError(400, 'invalid_input');
  if (target === 'agentdb') {
    // The upstream store is on Studio. A recovery request must supply its observed snapshot;
    // reading the existing D1 collection cannot truthfully advance an upstream cursor.
    if ((!c.capabilities.includes('recall:sync') || !c.capabilities.includes('connector:sync')) || !await resourceAllowed(env, c, 'source_db', SOURCE_DB)) throw new CoreError(403, 'forbidden');
    if (!input?.source_db) return syncCoverage(env, c, target);
    const synced = await syncRecall(env, c, input, now);
    const collection = await env.DB.prepare(`SELECT generation, observed_at, content_hash FROM recall_collections
      WHERE tenant_id=? AND namespace_id=? AND source_db=?`).bind(...scope(c), SOURCE_DB).first<any>();
    return { body: { ...synced.body, target, coverage: 'complete', source_repo: REPO,
      sync_cursor: { source_observed_at: collection.observed_at, generation: collection.generation, content_hash: collection.content_hash } }, targetId: SOURCE_DB };
  }
  if (input?.repo !== undefined && typeof input.repo !== 'string') throw new CoreError(400, 'invalid_input');
  const repos = input?.repo ? [input.repo] : c.sourceRepos.filter(repo => PERSONAL_SOURCE_REPOS.includes(repo));
  if (!repos.length || repos.some(repo => !PERSONAL_SOURCE_REPOS.includes(repo) || !c.sourceRepos.includes(repo)))
    throw new CoreError(403, 'source_not_allowlisted');
  const results = [];
  for (const repo of [...new Set<string>(repos)]) {
    // These functions persist a high-water mark only after the whole fetch completes.
    if (!await resourceAllowed(env, c, 'repo', repo)) throw new CoreError(403, 'source_not_allowlisted');
    const issues = await reconcile(env, c, repo);
    const pulls = await reconcilePulls(env, c, repo);
    results.push({ repo, issues, pulls, covered_through: issues.covered_through < pulls.covered_through ? issues.covered_through : pulls.covered_through });
  }
  return { body: { target, coverage: 'complete', repos: results }, targetId: input?.repo ?? 'github' };
}

/** Reads coverage without restamping an upstream observation as a successful sync. */
export async function syncCoverage(env: Env, c: Caller, target: string | null): Promise<Outcome> {
  if (!c.capabilities.includes('admin')) throw new CoreError(403, 'forbidden');
  if (target === 'agentdb') {
    if ((!c.capabilities.includes('recall:sync') || !c.capabilities.includes('connector:sync')) || !c.sourceRepos.includes(REPO) || !await resourceAllowed(env, c, 'source_db', SOURCE_DB)) throw new CoreError(403, 'forbidden');
    const row = await env.DB.prepare(`SELECT generation, observed_at, content_hash FROM recall_collections
      WHERE tenant_id=? AND namespace_id=? AND source_db=?`).bind(...scope(c), SOURCE_DB).first<any>();
    return { body: { target, coverage: row ? 'snapshot' : 'partial', advanced: false, source_db: SOURCE_DB,
      sync_cursor: row ? { source_observed_at: row.observed_at, generation: row.generation, content_hash: row.content_hash } : null }, targetId: SOURCE_DB };
  }
  if (target !== 'github') throw new CoreError(400, 'invalid_input');
  if ((!c.capabilities.includes('issue:read') || !c.capabilities.includes('connector:github'))) throw new CoreError(403, 'forbidden');
  const repos = [];
  for (const repo of c.sourceRepos.filter(repo => PERSONAL_SOURCE_REPOS.includes(repo))) {
    if (!await resourceAllowed(env, c, 'repo', repo)) continue;
    const rows = await Promise.all(['issue_coverage', 'pull_coverage'].map(table => env.DB.prepare(
      `SELECT covered_through, reconciled_at FROM ${table} WHERE tenant_id=? AND namespace_id=? AND repo=?`)
      .bind(...scope(c), repo).first<any>()));
    repos.push({ repo, issues: rows[0], pulls: rows[1], coverage: rows.every(Boolean) ? 'complete' : 'partial' });
  }
  return { body: { target, coverage: repos.length && repos.every(repo => repo.coverage === 'complete') ? 'complete' : 'partial', repos } };
}

export async function runSync(env: Env, c: Caller, input: any, target: string | null, now: Date): Promise<Outcome> {
  if (!c.capabilities.includes('admin')) throw new CoreError(403, 'forbidden');
  if (!input || typeof input.idempotency_key !== 'string' || !/^[\w.-]{8,128}$/.test(input.idempotency_key)) throw new CoreError(400, 'invalid_input');
  if (target === 'agentdb' && (!c.capabilities.includes('recall:sync') || !c.capabilities.includes('connector:sync')) || target === 'github' && (!c.capabilities.includes('issue:read') || !c.capabilities.includes('connector:github'))) throw new CoreError(403, 'forbidden');
  const tool = 'admin_sync', key = input.idempotency_key;
  const hash = await sha256Hex(JSON.stringify([target, input]));
  const prior = await env.DB.prepare('SELECT request_hash, result FROM idempotency WHERE token_id=? AND tool=? AND idempotency_key=?')
    .bind(c.tokenId, tool, key).first<any>();
  if (prior) {
    if (prior.request_hash !== hash) throw new CoreError(409, 'idempotency_conflict');
    return { body: JSON.parse(prior.result) };
  }
  const leaseKey = await sha256Hex(JSON.stringify(['admin-sync', c.tokenId, key]));
  const holder = crypto.randomUUID();
  await env.DB.prepare(`INSERT INTO cache_leases VALUES (?, ?, ?, ?, 1, ?)
    ON CONFLICT(tenant_id, namespace_id, identity_hash) DO UPDATE SET holder=excluded.holder, expires_at=excluded.expires_at
    WHERE cache_leases.expires_at <= ?`).bind(...scope(c), leaseKey, holder,
      new Date(now.getTime() + 120000).toISOString(), now.toISOString()).run();
  const lease = await env.DB.prepare('SELECT holder FROM cache_leases WHERE tenant_id=? AND namespace_id=? AND identity_hash=?')
    .bind(...scope(c), leaseKey).first<any>();
  if (lease?.holder !== holder) throw new CoreError(409, 'sync_in_progress');
  try {
  // Recheck after taking the claim: a completed caller may have released it after our first read.
  const completed = await env.DB.prepare('SELECT request_hash, result FROM idempotency WHERE token_id=? AND tool=? AND idempotency_key=?')
    .bind(c.tokenId, tool, key).first<any>();
  if (completed) {
    if (completed.request_hash !== hash) throw new CoreError(409, 'idempotency_conflict');
    return { body: JSON.parse(completed.result) };
  }
  const result = await executeSync(env, c, input, target, now);
  await env.DB.batch([
    env.DB.prepare(`INSERT INTO change_events (tenant_id, namespace_id, kind, name, version, change_kind, source_repo, actor_principal_id, created_at)
      VALUES (?, ?, 'sync', ?, 1, 'updated', ?, ?, ?)`).bind(...scope(c), target, REPO, c.principalId, now.toISOString()),
    // Sync changes have no disposable body to copy. The durable feed is immediately delivered.
    env.DB.prepare('INSERT INTO outbox (seq, applied_at) VALUES (last_insert_rowid(), ?)').bind(now.toISOString()),
    env.DB.prepare('INSERT INTO idempotency VALUES (?, ?, ?, ?, ?, ?)')
      .bind(c.tokenId, tool, key, hash, JSON.stringify(result.body), now.toISOString()),
  ]);
  return result;
  } finally {
    await env.DB.prepare('DELETE FROM cache_leases WHERE tenant_id=? AND namespace_id=? AND identity_hash=? AND holder=?')
      .bind(...scope(c), leaseKey, holder).run();
  }
}
