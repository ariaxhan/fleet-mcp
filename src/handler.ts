export interface Env {
  DB: D1Database;
  CACHE: KVNamespace;
  BLOBS: R2Bucket;
  BROWSER: Fetcher;
  RENDER_HUB: DurableObjectNamespace;
  FLEET_WAIT: DurableObjectNamespace;
  HANDOFF_COORDINATOR: DurableObjectNamespace;
  OPS_GUARD?: DurableObjectNamespace;
  ENVIRONMENT: string;
  FIXTURE_NAMESPACE: string;
  BUILD_SHA: string;
  BUILD_TIME: string;
  SWEEP_TOKEN?: string;
  TOKEN_HMAC_KEY?: string;
  GITHUB_TOKEN?: string;
  VERIFY_VERCEL_TOKEN?: string;
  GITHUB_WEBHOOK_SECRET?: string;
  OAUTH_REDIRECT_HOSTS?: string;
}
import { CacheError } from './cache';
import { authenticate, writeAudit, writeCompletionAudit, PolicyUnavailable, type Caller } from './auth';
import { publishDoc, deleteDoc, docHistory, getDoc, listReferences, referenceWhatChanged, changes, CoreError, type Outcome } from './core';
import { authenticateMachine, ingest, fleetStatus, fleetPreflight, fileCompare, type Machine } from './connector';
import { enqueueJob, recallLearn, readJob, fleetListJobs, leaseWork, jobResult, reconcile as reconcileConnector } from './jobs';

import { issueGet, issueList, issueChanges, githubWebhook } from './issues';
import { createBrief, reviseBrief, recordBriefRun, getBrief, listBriefs, briefRunHistory, getBriefRun } from './brief';
import { issueComment } from './issue-writes';
import { pullGet, pullList } from './pulls';
import { recallQuery, recallHealth, recallQuarantine } from './recall';

import { fleetGet, fleetList, fleetChanges } from './fleet';
import { fleetWait } from './wait';
import { handleMcp, MCP_PROTOCOL } from './mcp';
import { startAttempt, saveCheckpoint, resume, cancelAttempt, finishAttempt, runHistory, listSessions } from './handoff';
import { ingestVerification, verificationCheck, verificationGet, verificationList } from './verification';
import { verifyDeployStatus, verifyLiveCheck } from './verification-deploy';
import { renderCall, getRender, renderCancel, renderUsage } from './render';
import { LIMITS, admit, withDeadline, correlationOf, record, metrics } from './ops';

import { tokenAdminRoutes } from './token-admin';
import { allowlistAdmin, listAllowlist } from './allowlist-admin';
import { runSync, syncCoverage } from './sync-admin';
import { readAudit } from './audit';
import { armGrant, handleOAuth } from './oauth';

const adminInput = async (r: Request): Promise<any> => { try { return await r.json(); } catch { throw new CoreError(400, 'invalid_input'); } };
async function readInput(r: Request): Promise<any> {
  try { return await r.json(); } catch { throw new CoreError(400,'invalid_input'); }
}
async function publishReference(e: Env,c: Caller,r: Request,n: Date,retire = false): Promise<Outcome> {
  const input = await readInput(r);
  if (!input || typeof input !== 'object' || Array.isArray(input)
    || (input.base_version !== undefined && input.expected_version !== undefined && input.base_version !== input.expected_version)) throw new CoreError(400,'invalid_input');
  const normalized = {...input,name:input.name??input.path,expected_version:input.base_version??input.expected_version};
  return retire ? deleteDoc(e,c,normalized,n) : publishDoc(e,c,normalized,n);
}
const STAGE = 'shared-core-v1';
const ROUTES: Record<string, { method: string; operation: string;
  run: (env: Env, c: Caller, r: Request, u: URL, now: Date) => Promise<Outcome> }> = {
  ...tokenAdminRoutes,
  '/admin/oauth/arm': { method:'POST', operation:'oauth_arm', run:async(e,c,r,_u,n)=>armGrant(e,c,await adminInput(r),n) },
  '/admin/allowlist/add': { method:'POST', operation:'allowlist_add', run:async(e,c,r,_u,n)=>allowlistAdmin(e,c,await adminInput(r),n,'add') },
  '/admin/allowlist/remove': { method:'POST', operation:'allowlist_remove', run:async(e,c,r,_u,n)=>allowlistAdmin(e,c,await adminInput(r),n,'remove') },
  '/admin/allowlist/list': { method:'GET', operation:'allowlist_list', run:(e,c,_r,u)=>listAllowlist(e,c,Object.fromEntries(u.searchParams) as any) },
  '/admin/sync/run': { method:'POST', operation:'sync_run', run:async(e,c,r,u,n)=>runSync(e,c,await adminInput(r),u.searchParams.get('target')??'',n) },
  '/admin/sync/coverage': { method:'GET', operation:'sync_coverage', run:(e,c,_r,u)=>syncCoverage(e,c,u.searchParams.get('target')??'') },
  '/admin/audit': { method:'GET', operation:'audit_read', run:(e,c,_r,u)=>readAudit(e,c,u.searchParams) },
  '/v1/briefs/create': { method:'POST', operation:'brief_create', run:async(e,c,r,_u,n)=>createBrief(e,c,await readInput(r),n) },
  '/v1/briefs/revise': { method:'POST', operation:'brief_revise', run:async(e,c,r,_u,n)=>reviseBrief(e,c,await readInput(r),n) },
  '/v1/briefs/run': { method:'POST', operation:'brief_record_run', run:async(e,c,r,_u,n)=>recordBriefRun(e,c,await readInput(r),n) },
  '/v1/briefs/get': { method:'GET', operation:'brief_get', run:(e,c,_r,u,n)=>getBrief(e,c,u.searchParams,n) },
  '/v1/briefs/list': { method:'GET', operation:'brief_list', run:(e,c,_r,u,n)=>listBriefs(e,c,u.searchParams,n) },
  '/v1/briefs/history': { method:'GET', operation:'brief_run_history', run:(e,c,_r,u,n)=>briefRunHistory(e,c,u.searchParams,n) },
  '/v1/briefs/run/get': { method:'GET', operation:'brief_get_run', run:(e,c,_r,u,n)=>getBriefRun(e,c,u.searchParams,n) },
  '/v1/handoff/attempt': { method:'POST', operation:'handoff_start_attempt', run:async(e,c,r,_u,n)=> {
    let input; try { input=await r.json(); } catch { throw new CoreError(400,'invalid_input'); }
    return startAttempt(e,c,input,n);
  } },
  '/v1/handoff/checkpoint': { method:'POST', operation:'handoff_save_checkpoint', run:async(e,c,r,_u,n)=> {
    let input; try { input=await r.json(); } catch { throw new CoreError(400,'invalid_input'); }
    return saveCheckpoint(e,c,input,n);
  } },
  '/v1/handoff/cancel': { method:'POST', operation:'handoff_cancel_attempt', run:async(e,c,r,_u,n)=> {
    let input; try { input=await r.json(); } catch { throw new CoreError(400,'invalid_input'); }
    return cancelAttempt(e,c,input,n);
  } },
  '/v1/handoff/finish': { method:'POST', operation:'handoff_finish_attempt', run:async(e,c,r,_u,n)=> {
    let input; try { input=await r.json(); } catch { throw new CoreError(400,'invalid_input'); }
    return finishAttempt(e,c,input,n);
  } },
  '/v1/handoff/resume': { method:'GET', operation:'handoff_resume', run:(e,c,_r,u)=>resume(e,c,u.searchParams) },
  '/v1/handoff/history': { method:'GET', operation:'handoff_get_run_history', run:(e,c,_r,u,n)=>u.searchParams.has('brief_id')?briefRunHistory(e,c,u.searchParams,n):runHistory(e,c,u.searchParams) },
  '/v1/handoff/sessions': { method:'GET', operation:'handoff_list_sessions', run:(e,c,_r,u)=>listSessions(e,c,u.searchParams) },
  '/v1/verify/get': { method:'POST', operation:'verify_get', run:async(e,c,r,_u,n)=>verificationGet(e,c,await r.json(),n) },
  '/v1/verify/list-checks': { method:'GET', operation:'verify_list_checks', run:async(_e,c)=>verificationList(c) },
  '/v1/verify/deploy-status': { method:'POST', operation:'verify_deploy_status', run:async(e,c,r,_u,n)=>verifyDeployStatus(e,c,await r.json(),n) },
  '/v1/verify/live-check': { method:'POST', operation:'verify_live_check', run:async(e,c,r,_u,n)=>verifyLiveCheck(e,c,await r.json(),n) },
  '/v1/verify/check': { method:'POST', operation:'verify_check', run:async(e,c,r,_u,n)=>verificationCheck(e,c,await r.json(),n) },
  '/v1/render/usage': { method:'GET', operation:'verify_render_usage', run:async(e,c)=>renderUsage(e,c) },
  '/v1/render/jobs': { method:'POST', operation:'verify_render', run:async(e,c,r)=>renderCall(e,c,await r.json()) },
  '/v1/issues/comment': { method:'POST', operation:'issue_comment', run:async(e,c,r,_u,n)=> {
    let input; try { input=await r.json(); } catch { throw new CoreError(400,'invalid_input'); }
    return issueComment(e,c,input,n);
  } },
  '/v1/issues/changes': { method:'GET', operation:'issue_what_changed', run:(e,c,_r,u,n)=>issueChanges(e,c,u.searchParams,n) },
  '/v1/pulls/get': { method:'GET', operation:'pr_get', run:(e,c,_r,u,n)=>pullGet(e,c,u.searchParams,n) },
  '/v1/pulls/list': { method:'GET', operation:'pr_list', run:(e,c,_r,u,n)=>pullList(e,c,u.searchParams,n) },
  '/v1/issues/get': { method:'GET', operation:'issue_get', run:(e,c,_r,u,n)=>issueGet(e,c,u.searchParams,n) },
  '/v1/issues/list': { method:'GET', operation:'issue_list', run:(e,c,_r,u,n)=>issueList(e,c,u.searchParams,n) },
  '/v1/recall/query': { method:'GET', operation:'recall_query', run:(e,c,_r,u,n)=>recallQuery(e,c,u.searchParams,n) },
  '/v1/recall/health': { method:'GET', operation:'recall_store_health', run:(e,c,_r,u,n)=>recallHealth(e,c,u.searchParams,n) },
  '/v1/exemplars/get': { method:'GET', operation:'exemplar_get', run:(e,c,_r,u,n)=>getDoc(e,c,{
    name:u.searchParams.get('name'),version:u.searchParams.get('version'),since_version:u.searchParams.get('since_version'),
    max_age_s:u.searchParams.get('max_age_s'),allow_stale:u.searchParams.get('allow_stale'),consistency:u.searchParams.get('consistency'),
  },n,'exemplar') },
  '/v1/exemplars/list': { method:'GET', operation:'exemplar_list', run:(e,c,_r,u,n)=>listReferences(e,c,'exemplar',u.searchParams.get('prefix'),Number(u.searchParams.get('limit')??50),n) },
  '/v1/docs/list': { method:'GET', operation:'exemplar_list_docs', run:(e,c,_r,u,n)=>listReferences(e,c,'doc',u.searchParams.get('prefix'),Number(u.searchParams.get('limit')??50),n) },
  '/v1/exemplars/diff': { method:'GET', operation:'exemplar_what_changed', run:(e,c,_r,u,n)=>referenceWhatChanged(e,c,'exemplar',u.searchParams.get('name'),u.searchParams.get('since_version'),n) },
  '/v1/docs/diff': { method:'GET', operation:'doc_what_changed', run:(e,c,_r,u,n)=>referenceWhatChanged(e,c,'doc',u.searchParams.get('name')??u.searchParams.get('path'),u.searchParams.get('since_version'),n) },
  '/v1/refs/publish': { method:'POST', operation:'ref_publish', run:(e,c,r,_u,n)=>publishReference(e,c,r,n) },
  '/admin/ref/publish': { method:'POST', operation:'ref_publish', run:(e,c,r,_u,n)=> {
    if (!c.capabilities.includes('admin')) throw new CoreError(403,'forbidden');
    return publishReference(e,c,r,n);
  } },
  '/admin/ref/retire': { method:'POST', operation:'ref_delete', run:(e,c,r,_u,n)=> {
    if (!c.capabilities.includes('admin')) throw new CoreError(403,'forbidden');
    return publishReference(e,c,r,n,true);
  } },
  '/v1/docs/get': { method: 'GET', operation: 'exemplar_get_doc', run: (env, c, _r, u, now) => getDoc(env, c, {
    name: u.searchParams.get('name')??u.searchParams.get('path'), version: u.searchParams.get('version'), since_version: u.searchParams.get('since_version'),
    max_age_s: u.searchParams.get('max_age_s'), allow_stale: u.searchParams.get('allow_stale'), consistency: u.searchParams.get('consistency'),
  }, now) },
  '/v1/docs/publish': { method: 'POST', operation: 'ref_publish', run: async (env, c, r, _u, now) => {
    let input; try { input = await r.json(); } catch { throw new CoreError(400, 'invalid_input'); }
    return publishDoc(env, c, input as never, now);
  } },
  '/v1/docs/delete': { method: 'POST', operation: 'ref_delete', run: async (env, c, r, _u, now) => {
    let input; try { input = await r.json(); } catch { throw new CoreError(400, 'invalid_input'); }
    return deleteDoc(env, c, input as never, now);
  } },
  '/v1/docs/history': { method: 'GET', operation: 'exemplar_history', run: (env, c, _r, u, now) => docHistory(env, c, u.searchParams.get('name'), now) },
  '/v1/changes': { method: 'GET', operation: 'doc_what_changed_since', run: (env, c, _r, u, now) =>
    changes(env, c, u.searchParams.get('cursor'), now) },
  '/v1/fleet/preflight': { method:'POST', operation:'fleet_preflight', run:async(e,c,r,_u,n)=>{
    let input; try { input=await r.json(); } catch { throw new CoreError(400,'invalid_input'); }
    return fleetPreflight(e,c,input,n);
  } },
  '/v1/fleet/jobs': { method:'GET', operation:'fleet_list_jobs', run:(e,c,_r,u,n)=>fleetListJobs(e,c,n,u.searchParams) },
  '/v1/fleet/job': { method:'GET', operation:'fleet_get_job', run:(e,c,_r,u,n)=>readJob(e,c,u.searchParams,n,true) },
  '/v1/fleet/get': { method:'GET', operation:'fleet_get_flight', run:(e,c,_r,u,n)=>fleetGet(e,c,u.searchParams,n) },
  '/v1/fleet/list': { method:'GET', operation:'fleet_list_flights', run:(e,c,_r,u,n)=>fleetList(e,c,u.searchParams,n) },
  '/v1/fleet/changes': { method:'GET', operation:'fleet_what_changed_since', run:(e,c,_r,u,n)=>fleetChanges(e,c,u.searchParams,n) },
  '/v1/fleet/wait': { method:'POST', operation:'fleet_wait_for', run:async(e,c,r)=> {
    let input; try { input=await r.json(); } catch { throw new CoreError(400,'invalid_input'); }
    return fleetWait(e,c,input,r.signal);
  } },
  '/v1/connector/jobs': { method: 'POST', operation: 'connector_enqueue_job', run: async (e, c, r, _u, n) => {
    let input; try { input = await r.json(); } catch { throw new CoreError(400, 'invalid_input'); }
    return enqueueJob(e, c, input, n);
  } },
  '/v1/connector/job': { method: 'GET', operation: 'connector_read_job', run: (e, c, _r, u, n) => readJob(e, c, u.searchParams, n) },
  '/v1/recall/learn': { method: 'POST', operation: 'recall_learn', run: async (e, c, r, _u, n) => {
    let input; try { input = await r.json(); } catch { throw new CoreError(400, 'invalid_input'); }
    return recallLearn(e, c, input, n);
  } },
  '/v1/recall/quarantine': { method: 'POST', operation: 'recall_quarantine', run: async (e, c, r, _u, n) => {
    let input; try { input = await r.json(); } catch { throw new CoreError(400, 'invalid_input'); }
    return recallQuarantine(e, c, input, n);
  } },
  '/v1/fleet/status': { method: 'GET', operation: 'fleet_status', run: (env, c, _r, _u, now) => fleetStatus(env, c, now) },
  '/v1/fleet/file-compare': { method: 'GET', operation: 'fleet_file_compare', run: (env, c, _r, u, now) =>
    fileCompare(env, c, u.searchParams.get('repo'), u.searchParams.get('path'), now) },
};

/** Sidecar push: signed by the machine key, never a bearer token; audit precedes ingestion. */
type ConnectorOp = (env: Env, m: Machine, raw: Uint8Array<ArrayBuffer>, now: Date) => Promise<Outcome>;
const CONNECTOR_ROUTES: Record<string, [string, string, ConnectorOp]> = {
  '/ingest/fleet': ['POST', 'connector_ingest_fleet', ingest],
  '/ingest/verification': ['POST', 'connector_ingest_verification', ingestVerification],
  '/connector/work': ['GET', 'connector_lease_work', (e, m, _r, n) => leaseWork(e, m, n)],
  '/connector/result': ['POST', 'connector_job_result', jobResult],
  '/connector/reconcile': ['POST', 'connector_reconcile', reconcileConnector],
};

async function connectorIngest(request: Request, env: Env, operation: string, op: ConnectorOp, correlationId: string): Promise<Response> {
  const start = Date.now(), now = new Date();
  const raw = new Uint8Array(await request.arrayBuffer());
  let machine;
  try { machine = await authenticateMachine(request, env, raw, now); } catch { return json({ error: 'policy_unavailable' }, 503); }
  const base = { operation, correlationId, caller: null };
  if (!machine) {
    await writeAudit(env, { ...base, result: 'unauthenticated', latencyMs: Date.now() - start }, now).catch(() => {});
    return json({ error: 'unauthorized' }, 401);
  }
  try { await writeAudit(env, { ...base, result: 'started', targetId: machine.machineId }, now); } catch { return json({ error: 'audit_unavailable' }, 503); }
  let status = 200, payload: Record<string, unknown>;
  try { payload = (await op(env, machine, raw, now)).body; } catch (e) {
    status = e instanceof CoreError ? e.status : 500; payload = { error: e instanceof CoreError ? e.code : 'internal_error' };
  }
  await writeCompletionAudit(env, { ...base, result: status < 400 ? 'ok' : String(payload.error), targetId: machine.machineId,
    latencyMs: Date.now() - start, size: raw.byteLength }, new Date()).catch(() => {});
  return json({ ...payload, correlation_id: correlationId }, status);
}

/** Authenticated core route: audit precedes dispatch, and audit failure denies the operation. */
async function protectedRoute(request: Request, env: Env, url: URL, route: typeof ROUTES[string], correlationId: string): Promise<Response> {
  const start = Date.now(), now = new Date();
  let caller: Caller | null;
  try { caller = await authenticate(request, env, now); } catch (e) {
    return json({ error: e instanceof PolicyUnavailable ? 'policy_unavailable' : 'internal_error' }, 503);
  }
  const base = { caller, operation: route.operation, correlationId };
  if (!caller) {
    await writeAudit(env, { ...base, result: 'unauthenticated', latencyMs: Date.now() - start }, now).catch(() => {});
    return json({ error: 'unauthorized' }, 401);
  }
  try { await writeAudit(env, { ...base, result: 'started' }, now); } catch { return json({ error: 'audit_unavailable' }, 503); }
  let status = 500, payload: Record<string, unknown> = { error: 'internal_error' }, out: Outcome | null = null;
  const deadline = LIMITS.deadlineMs[route.operation] ?? LIMITS.defaultDeadlineMs;
  let release = async () => {};
  try {
    if (url.pathname.startsWith('/admin/') && !caller.capabilities.includes('admin')) throw new CoreError(403, 'forbidden');
    release = await admit(env, caller.principalId, route.operation, deadline);
    const bounded = await boundedBody(request, route.operation);
    out = await withDeadline(deadline, () => route.run(env, caller, bounded, url, now));
    status = out.status ?? 200; payload = out.body;
  } catch (e) {
    if (e instanceof CoreError || e instanceof CacheError) { status = e.status; payload = { error: e.code, ...e.detail }; }
    else if (e instanceof SyntaxError) { status = 400; payload = { error: 'invalid_input' }; }
  } finally { await release(); }
  const meta = (payload.meta ?? payload) as Record<string, unknown>;
  if (meta.cache_status === 'stale' && typeof meta.source_observed_at === 'string')
    await record(env, 'stale_served', route.operation, (Date.now() - Date.parse(meta.source_observed_at)) / 1000, correlationId);
  await writeCompletionAudit(env, { ...base, result: status < 400 ? 'ok' : String(payload.error), targetId: out?.targetId,
    latencyMs: Date.now() - start, size: out?.size, contentDigest: out?.digest, ...out?.audit }, new Date());
  // No response payload survives revocation while a bounded operation was running.
  try {
    const current = await authenticate(request, env, new Date());
    if (!current) return json({ error: 'unauthorized', correlation_id: correlationId }, 401);
    if (current.policyRevision !== caller.policyRevision && !url.pathname.startsWith('/admin/'))
      return json({ error: 'policy_changed', correlation_id: correlationId }, 409);
  } catch { return json({ error: 'policy_unavailable', correlation_id: correlationId }, 503); }
  return json({ ...payload, correlation_id: correlationId }, status);
}

/** Payload bound per tool, enforced on the bytes actually read, not only the declared length. */
async function boundedBody(request: Request, operation: string): Promise<Request> {
  if (request.method === 'GET') return request;
  const limit = LIMITS.payloadBytes[operation] ?? LIMITS.defaultPayloadBytes;
  if (Number(request.headers.get('content-length') ?? 0) > limit) throw new CoreError(413, 'payload_too_large', { limit_bytes: limit });
  const raw = await request.arrayBuffer();
  if (raw.byteLength > limit) throw new CoreError(413, 'payload_too_large', { limit_bytes: limit });
  return new Request(request.url, { method: request.method, headers: request.headers, body: raw, signal: request.signal });
}

const json = (value: unknown, status = 200) => Response.json(value, {
  status, headers: { 'cache-control': 'no-store', 'x-content-type-options': 'nosniff' },
});

export async function handle(request: Request, env: Env): Promise<Response> {
  const correlationId = correlationOf(request);
  const response = await route(request, env, correlationId);
  const out = new Response(response.body, response);
  out.headers.set('x-correlation-id', correlationId);
  return out;
}

async function route(request: Request, env: Env, correlationId: string): Promise<Response> {
  const url = new URL(request.url), path = url.pathname;
  if(path === '/mcp') return handleMcp(request,env,handle);
  const oauth = await handleOAuth(request, env);
  if (oauth) return oauth;
  const signed = CONNECTOR_ROUTES[path];
  if (signed) return request.method === signed[0] ? connectorIngest(request, env, signed[1], signed[2], correlationId) : json({ error: 'method_not_allowed' }, 405);
  const cancelMatch=/^\/v1\/render\/jobs\/([a-f0-9-]{36})\/cancel$/.exec(path);
  if(cancelMatch) {
    if(request.method!=='POST') return json({error:'method_not_allowed'},405);
    try {
      const c=await authenticate(request,env,new Date());
      if(!c) return json({error:'unauthorized'},401);
      await writeAudit(env,{caller:c,operation:'verify_render_cancel',correlationId,result:'started'},new Date());
      const o=await renderCancel(env,c,cancelMatch[1]);
      return json(o.body,o.status??200);
    } catch(e) { return json({error:e instanceof CoreError?e.code:'policy_unavailable'},e instanceof CoreError?e.status:503); }
  }
  const renderMatch=/^\/v1\/render\/jobs\/([a-f0-9-]{36})(\/screenshot)?$/.exec(path);
  if(renderMatch) {
    if(request.method!=='GET') return json({error:'method_not_allowed'},405);
    try {
      const c=await authenticate(request,env,new Date());
      if(!c) return json({error:'unauthorized'},401);
      await writeAudit(env,{caller:c,operation:'verify_render_read',correlationId,result:'started'},new Date());
      return await getRender(env,c,renderMatch[1],!!renderMatch[2]);
    } catch(e) { return json({error:e instanceof CoreError?e.code:'policy_unavailable'},e instanceof CoreError?e.status:503); }
  }
  if(path === '/webhooks/github' && request.method === 'POST') return githubWebhook(request,env);
  const found = ROUTES[path];
  if (found) return request.method === found.method ? protectedRoute(request, env, url, found, correlationId) : json({ error: 'method_not_allowed' }, 405);
  if (request.method !== 'GET') return json({ error: 'not_implemented' }, 501);
  if (path === '/health') return json({ status: 'ok', service: 'fleet-mcp', stage: STAGE });
  if (path === '/version') return json({
    commit: env.BUILD_SHA ?? 'development', build_time: env.BUILD_TIME ?? null,
    environment: env.ENVIRONMENT, stage: STAGE, mcp_protocol: MCP_PROTOCOL, ops: true,
  });
  // Operational metrics and alerts: same fixture probe credential, aggregate counts only, no corpus content.
  if (path === '/internal/ops') {
    if (!env.SWEEP_TOKEN || request.headers.get('authorization') !== `Bearer ${env.SWEEP_TOKEN}`)
      return json({ error: 'unauthorized' }, 401);
    try { return json({ environment: env.ENVIRONMENT, ...await metrics(env) }); }
    catch { return json({ error: 'metrics_unavailable' }, 503); }
  }
  // This credential authorizes only fixed fixture probes, never corpus access.
  if (path === '/internal/fixture') {
    if (!env.SWEEP_TOKEN || request.headers.get('authorization') !== `Bearer ${env.SWEEP_TOKEN}`)
      return json({ error: 'unauthorized' }, 401);
    try {
      const row = await env.DB.prepare('SELECT namespace_id FROM scaffold_fixture WHERE namespace_id = ?')
        .bind(env.FIXTURE_NAMESPACE).first();
      const [cache, blob, wait, handoff] = await Promise.all([
        env.CACHE.get(`${env.FIXTURE_NAMESPACE}/absent`),
        env.BLOBS.head(`${env.FIXTURE_NAMESPACE}/absent`),
        env.FLEET_WAIT.get(env.FLEET_WAIT.idFromName(env.FIXTURE_NAMESPACE)).fetch('https://fixture/health'),
        env.HANDOFF_COORDINATOR.get(env.HANDOFF_COORDINATOR.idFromName(env.FIXTURE_NAMESPACE)).fetch('https://fixture/health'),
      ]);
      const checks = { d1: row !== null, kv: cache === null, r2: blob === null,
        durable_wait: wait.ok, durable_handoff: handoff.ok, browser_binding: !!env.BROWSER };
      return json({ namespace: env.FIXTURE_NAMESPACE, checks,
        browser_execution: 'deferred_to_spike' }, Object.values(checks).every(Boolean) ? 200 : 503);
    } catch {
      return json({ error: 'fixture_dependency_failed' }, 503);
    }
  }
  // Unregistered routes stay disabled in the bounded spike.
  return json({ error: 'not_found' }, 404);
}

