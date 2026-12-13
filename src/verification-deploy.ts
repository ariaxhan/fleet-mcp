import type { Env } from './handler';
import type { Caller } from './auth';
import { CoreError, PERSONAL_SOURCE_REPOS, type Outcome } from './core';
import { CacheError, lookupResult, storeResult, type Stored } from './cache';

type ProbeEnv = Env & { VERIFY_VERCEL_TOKEN?: string };
type Deployment = { provider: 'vercel'; id: string };
type Fetch = typeof fetch;
async function bounded<T>(action: () => Promise<T>, timeout: number): Promise<T> {
  let timer: ReturnType<typeof setTimeout> | undefined;
  try { return await Promise.race([action(), new Promise<never>((_, reject) => {
    timer = setTimeout(() => reject(new CoreError(409, 'freshness_unmet', { reason: 'observation_timeout' })), Math.max(1, timeout));
  })]); } finally { clearTimeout(timer); }
}
function deploymentOf(value: any): Deployment {
  if (!value || value.provider !== 'vercel' || !/^dpl_[A-Za-z0-9]{8,128}$/.test(value.id ?? ''))
    throw new CoreError(400, 'immutable_deployment_required');
  return { provider: value.provider, id: value.id };
}
function urlOf(value: unknown): string {
  if (typeof value !== 'string') throw new CoreError(400, 'invalid_url');
  let u: URL;
  try { u = new URL(value); } catch { throw new CoreError(400, 'invalid_url'); }
  if (u.protocol !== 'https:' || u.username || u.password || u.hash || u.port || !u.hostname.includes('.')
    || /^[\d.]+$/.test(u.hostname) || u.hostname.endsWith('.local')) throw new CoreError(400, 'invalid_url');
  return u.href;
}
async function authorize(env: Env, c: Caller, capability: string, d: Deployment, url = '') {
  if (!c.capabilities.includes(capability)) throw new CoreError(403, 'forbidden');
  const rows = await env.DB.prepare(`SELECT source_repo FROM verify_target_grants WHERE tenant_id=? AND namespace_id=?
    AND token_id=? AND provider=? AND deployment_id=? AND url=?`)
    .bind(c.tenantId, c.namespaceId, c.tokenId, d.provider, d.id, url).all<{ source_repo: string }>();
  if (!rows.results.some(r => PERSONAL_SOURCE_REPOS.includes(r.source_repo) && c.sourceRepos.includes(r.source_repo)))
    throw new CoreError(404, 'not_found');
}
function options(input: any) {
  if (!input || typeof input !== 'object' || (input.force !== undefined && typeof input.force !== 'boolean')
    || (input.allow_stale !== undefined && typeof input.allow_stale !== 'boolean')
    || (input.max_age_s !== undefined && (!Number.isFinite(input.max_age_s) || input.max_age_s < 0))
    || !['cached', 'validated', 'strong'].includes(input.consistency ?? 'cached')
    || (input.gating !== undefined && typeof input.gating !== 'boolean')) throw new CoreError(400, 'invalid_input');
}
function identity(env: Env, probe: string, target: unknown) {
  if (!env.BUILD_SHA || !env.ENVIRONMENT) throw new CoreError(409, 'freshness_unmet', { reason: 'prober_identity_missing' });
  return { probe, probe_version: '1', target,
    environment: { worker_deploy: env.BUILD_SHA, environment: env.ENVIRONMENT, runtime: 'cloudflare-workers-fetch-v1' } };
}
async function readText(r: Response, started: number): Promise<string> {
  const reader = r.body?.getReader();
  let text = '', size = 0;
  const decoder = new TextDecoder();
  if (reader) {
    try {
      for (;;) {
        const next = await bounded(() => reader.read(), 15_000 - (Date.now() - started));
        if (next.done) break;
        size += next.value.length;
        if (size > 1024 * 1024) throw new CoreError(409, 'freshness_unmet', { reason: 'response_too_large' });
        text += decoder.decode(next.value, { stream: true });
      }
      text += decoder.decode();
    } finally { void reader.cancel().catch(() => {}); }
  }
  return text;
}
function response(stored: Stored, id: Record<string, unknown>, now: Date): Outcome {
  return { body: { ...(stored.result as object), ...stored, identity: id, served_at: now.toISOString() } };
}
async function cached(env: Env, c: Caller, id: Record<string, unknown>, input: any, ttl: number, now: Date) {
  if (input.force || input.gating || ['validated', 'strong'].includes(input.consistency)) return null;
  try { return await lookupResult(env, c, 'live_probe', id,
    { maxAgeS: Math.min(input.max_age_s ?? ttl, ttl), allowStale: input.allow_stale ?? false }, now); }
  catch (e) { if (e instanceof CacheError && e.code === 'freshness_unmet') return null; throw e; }
}

/** Provider observations are keyed by immutable deployment ID, never a mutable alias. */
export async function verifyDeployStatus(env: ProbeEnv, c: Caller, input: any, now: Date, request: Fetch = fetch): Promise<Outcome> {
  const started = Date.now();
  options(input);
  const d = deploymentOf(input.deployment);
  await authorize(env, c, 'verify:deploy', d);
  const id = identity(env, 'deploy-status', d);
  const prior = await cached(env, c, id, { ...input, max_age_s: 300, gating: input.gating ?? true }, 300, now);
  if (prior) {
    const ttl = (prior.result as any).readyState === 'ERROR' ? 300 : 30;
    const age = (now.getTime() - Date.parse(prior.source_observed_at)) / 1000;
    if (age <= Math.min(input.max_age_s ?? ttl, ttl)) return response({ ...prior, result: { ...(prior.result as object), gate_passed: false } }, id, now);
  }
  let r: Response, body: any;
  try {
    r = await bounded(() => request(`https://api.vercel.com/v13/deployments/${encodeURIComponent(d.id)}`, {
      headers: env.VERIFY_VERCEL_TOKEN ? { authorization: `Bearer ${env.VERIFY_VERCEL_TOKEN}` } : {},
      redirect: 'manual', signal: AbortSignal.timeout(15_000), cache: 'no-store' }), 15_000);
    if (!r.ok) throw new Error('upstream');
    body = JSON.parse(await readText(r, started));
    if (body.id !== d.id || !['READY', 'ERROR', 'BUILDING', 'QUEUED', 'CANCELED', 'INITIALIZING'].includes(body.readyState)) throw new Error('identity');
  } catch { throw new CoreError(409, 'freshness_unmet', { reason: 'deployment_observation_failed' }); }
  const observed = new Date(now.getTime() + Math.max(0, Date.now() - started));
  const result = { deployment: d, readyState: body.readyState, build_status: body.readyState,
    deploy_url: typeof body.url === 'string' ? `https://${body.url}` : null, checked_at: observed.toISOString(),
    gate_passed: (input.gating ?? true) && body.readyState === 'READY' };
  return response(await storeResult(env, c, 'live_probe', id, result, observed.toISOString(), observed, { force: input.force }), id, observed);
}

/** Gating always observes the page and verifies a deployment marker on the response. */
export async function verifyLiveCheck(env: Env, c: Caller, input: any, now: Date, request: Fetch = fetch): Promise<Outcome> {
  const started = Date.now();
  options(input);
  const d = deploymentOf(input.deployment), url = urlOf(input.url);
  if (typeof input.expected_text !== 'string' || !input.expected_text || input.expected_text.length > 4096)
    throw new CoreError(400, 'invalid_input');
  await authorize(env, c, 'verify:live', d, url);
  const id = identity(env, 'live-check', { deployment: d, url, expected_text: input.expected_text });
  const gating = input.gating ?? true;
  const prior = await cached(env, c, id, { ...input, gating }, 60, now);
  if (prior) {
    const chain = (prior.result as any).redirect_chain;
    if (Array.isArray(chain) && chain.length > 0 && chain[0] === url
      && chain[chain.length - 1] === (prior.result as any).final_url) {
      for (const target of chain) await authorize(env, c, 'verify:live', d, urlOf(target));
      return response({ ...prior, result: { ...(prior.result as object), gate_passed: false } }, id, now);
    }
  }
  let current = url, r: Response | undefined;
  const chain: string[] = [];
  try {
    for (let redirects = 0; redirects <= 5; redirects++) {
      await authorize(env, c, 'verify:live', d, current);
      chain.push(current);
      r = await bounded(() => request(current, { redirect: 'manual', signal: AbortSignal.timeout(15_000), cache: 'no-store',
        headers: { 'cache-control': 'no-cache' } }), 15_000 - (Date.now() - started));
      if (![301, 302, 303, 307, 308].includes(r.status)) break;
      const location = r.headers.get('location');
      void r.body?.cancel().catch(() => {});
      if (!location || redirects === 5) throw new CoreError(409, 'freshness_unmet', { reason: 'redirect_limit' });
      current = urlOf(new URL(location, current).href);
    }
    if (!r) throw new Error('empty');
    const marker = r.headers.get('x-fleet-deployment-id') ?? r.headers.get('x-deployment-id');
    if (marker !== d.id) throw new CoreError(409, 'freshness_unmet', { reason: 'deployment_identity_unverified' });
    const text = await readText(r, started);
    const found = text.includes(input.expected_text);
    const observed = new Date(now.getTime() + Math.max(0, Date.now() - started));
    const result = { deployment: d, url, final_url: current, redirect_chain: chain, found, http_status: r.status,
      response_excerpt: found ? input.expected_text.slice(0, 256) : text.slice(0, 256),
      checked_at: observed.toISOString(), gate_passed: gating && r.ok && found, deployment_verified: true };
    return response(await storeResult(env, c, 'live_probe', id, result, observed.toISOString(), observed, { force: input.force }), id, observed);
  } catch (e) {
    if (e instanceof CoreError) throw e;
    throw new CoreError(409, 'freshness_unmet', { reason: 'live_observation_failed' });
  }
}
