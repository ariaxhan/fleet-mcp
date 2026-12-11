import type { Env } from './handler';
import type { Caller } from './auth';
import { copyInvalidate } from './cache';

export const SOURCE_DB = 'ariaxhan/fleet-mcp/_meta/agentdb/agent.db';
export const REPO = 'ariaxhan/fleet-mcp';
export const KINDS = ['failure', 'gotcha', 'pattern', 'preference'];
export const scope = (c: Caller) => [c.tenantId, c.namespaceId];

/** Corpus generation bump: every write that changes what a query may return (learn, moderation, sync) raises it. */
export const bumpGeneration = (env: Env, c: Caller) =>
  env.DB.prepare('UPDATE recall_collections SET generation = generation + 1 WHERE tenant_id = ? AND namespace_id = ? AND source_db = ?')
    .bind(...scope(c), SOURCE_DB);

/** Eviction of cached rankings. Keys embed the generation, so a missed eviction can never serve an old corpus. */
export async function evictRecallCache(env: Env, c: Caller): Promise<void> {
  try { await copyInvalidate(env, c, 'recall_query', ''); } catch { /* disposable copy */ }
}
