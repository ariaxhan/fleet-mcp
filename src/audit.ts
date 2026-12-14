import type { AuditEntry, Caller } from './auth';
import type { Env } from './handler';
import { CoreError, type Outcome } from './core';

export const AUDIT_SANITIZER_VERSION = 1;
// Each operation opts into fields. Unknown operations retain only a fixed code and correlation ID.
const OPERATIONS = ["brief_create", "brief_get", "brief_get_run", "brief_list", "brief_record_run", "brief_revise", "brief_run_history", "fleet_get_job", "fleet_list_jobs", "fleet_preflight", "exemplar_get", "exemplar_list", "exemplar_list_docs", "exemplar_what_changed", "doc_what_changed", "allowlist_add", "allowlist_list", "allowlist_remove", "audit_read", "connector_enqueue_job", "connector_ingest_fleet", "connector_ingest_verification", "connector_job_result", "connector_lease_work", "connector_read_job", "connector_reconcile", "doc_what_changed_since", "exemplar_get_doc", "exemplar_history", "fleet_file_compare", "fleet_get_flight", "fleet_list_flights", "fleet_status", "fleet_wait_for", "fleet_what_changed_since", "github_reconcile", "github_webhook", "handoff_cancel_attempt", "handoff_finish_attempt", "handoff_get_run_history", "handoff_list_sessions", "handoff_resume", "handoff_save_checkpoint", "handoff_start_attempt", "issue_comment", "issue_get", "issue_list", "issue_what_changed", "oauth_arm", "pr_get", "pr_list", "recall_learn", "recall_quarantine", "recall_query", "recall_store_health", "recall_sync", "ref_delete", "ref_publish", "sync_coverage", "sync_run", "token_get", "token_issue", "token_list", "token_revoke", "token_rotate", "verify_check", "verify_render", "verify_render_read", "verify_render_cancel", "verify_render_usage"];
const RESULTS = new Set(['delta_unavailable','policy_changed','token_inactive','token_conflict','sync_in_progress','grant_ceiling_exceeded',"artifact_corrupt", "artifact_missing", "attempt_not_running", "circuit_open", "comment_write_pending", "comment_write_uncertain", "cursor_expired", "deadline_exceeded", "deleted", "fence_conflict", "forbidden", "freshness_unmet", "github_files_incomplete", "github_invalid_response", "github_pagination_incomplete", "github_response_invalid", "github_unavailable", "github_write_unavailable", "grant_ceiling_exceeded", "idempotency_conflict", "incomplete_identity", "integrity_failure", "internal_error", "invalid_condition", "invalid_cursor", "invalid_identity", "invalid_input", "invalid_render_id", "invalid_timeout", "invalid_transition", "invalid_wait_id", "lesson_quarantined", "machine_not_found", "moderation_conflict", "not_found", "observation_conflict", "ok", "payload_too_large", "pin_not_found", "policy_unavailable", "reconciliation_incomplete", "render_artifact_missing", "render_capacity", "render_not_complete", "render_not_found", "run_id_conflict", "source_identity_mismatch", "source_not_allowlisted", "stale_fence", "started", "store_not_synced", "store_unavailable", "task_mismatch", "token_conflict", "token_inactive", "unauthenticated", "unknown_result", "unsupported_kind", "upload_hash_mismatch", "upstream_unavailable", "version_conflict", "version_unavailable", "wait_capacity", "wait_expired", "wait_not_found", "wait_notification_failed"]);
const CONTENT_OPS = ['exemplar_get_doc', 'exemplar_get', 'ref_publish', 'ref_delete', 'verify_check'];
const SCHEMAS = new Map(OPERATIONS.map(op => [op, new Set(['caller', 'targetId', 'latencyMs', ...(CONTENT_OPS.includes(op) ? ['size','contentDigest'] : [])])]));
const safeId = (v: unknown): string | null => typeof v === 'string' && v.length <= 256
  && /^[A-Za-z0-9_:/@.-]+$/.test(v) && !/fmt_|Bearer|https?:|[?#]|[A-Za-z0-9_-]{43,}/i.test(v) ? v : null;
const count = (v: unknown): number | undefined => typeof v === 'number' && Number.isSafeInteger(v) && v >= 0 ? v : undefined;

/** Rebuild from a versioned typed field allowlist before any persistence or error logging. */
export function sanitizeAudit(input: AuditEntry): AuditEntry {
  const schema = SCHEMAS.get(input.operation);
  const e: AuditEntry = {
    operation: schema ? input.operation : 'unknown_operation',
    correlationId: /^[A-Za-z0-9_.-]{8,64}$/.test(input.correlationId) && !/fmt_|[A-Za-z0-9_-]{43,}/i.test(input.correlationId)
      ? input.correlationId : 'invalid_correlation',
    result: RESULTS.has(input.result) ? input.result : 'unknown_result',
  };
  if (!schema) return e;
  if (['token_issue','token_rotate','token_revoke','allowlist_add','allowlist_remove'].includes(e.operation)) {
    const reasons = ['issue','rotation','compromise','retired','access_removed','initial_seed','resource_added','resource_removed','policy_update','fixture_grant','fixture_remove'];
    if (input.reasonCode !== undefined) e.reasonCode = reasons.includes(input.reasonCode) ? input.reasonCode : 'unspecified_reason';
    if (input.filterId !== undefined) e.filterId = ['repo','document','exemplar','source_path','lesson_collection','source_db','upload','artifact','checkpoint','session','url','deployment','deployment_project','resource','browser_profile','benchmark_run','fixture_manifest'].includes(input.filterId) ? input.filterId : undefined;
  }
  if (input.caller && schema.has('caller')) {
    const c = input.caller;
    e.caller = { tenantId: safeId(c.tenantId) ?? '', namespaceId: safeId(c.namespaceId) ?? '',
      principalId: safeId(c.principalId) ?? '', tokenId: /^[a-f0-9]{32}$/.test(c.tokenId) ? c.tokenId : '',
      policyRevision: count(c.policyRevision) ?? 0, capabilities: [], sourceRepos: [] };
  }
  if (schema.has('targetId')) e.targetId = safeId(input.targetId);
  if (schema.has('latencyMs')) e.latencyMs = count(input.latencyMs);
  if (schema.has('size')) e.size = count(input.size);
  // Only content-serving operations designate a non-secret artifact digest.
  if (schema.has('contentDigest')
      && typeof input.contentDigest === 'string' && /^[a-f0-9]{64}$/.test(input.contentDigest))
    e.contentDigest = input.contentDigest;
  return e;
}

/** Authorized metadata only, with bounded pagination and no foreign count or cursor. */
export async function readAudit(env: Env, c: Caller, q: URLSearchParams): Promise<Outcome> {
  if (!c.capabilities.includes('admin') || !c.capabilities.includes('audit:read')) throw new CoreError(403, 'forbidden');
  const after = Number(q.get('after') ?? 0), limit = Number(q.get('limit') ?? 50);
  if (!Number.isSafeInteger(after) || after < 0 || !Number.isSafeInteger(limit) || limit < 1 || limit > 100)
    throw new CoreError(400, 'invalid_input');
  const { results } = await env.DB.prepare(`SELECT operation,target_id,policy_revision,correlation_id,result,
    latency_ms,size,content_digest,created_at,principal_id,token_id,sanitizer_version,reason_code,filter_id FROM audit
    WHERE tenant_id=? AND namespace_id=? ORDER BY id LIMIT ? OFFSET ?`)
    .bind(c.tenantId, c.namespaceId, limit, after).all<Record<string, unknown>>();
  return { body: { sanitizer_version: AUDIT_SANITIZER_VERSION, entries: results.map(r => {
      const e = sanitizeStoredAudit(r, c);
      return {operation:e.operation,target_id:e.targetId??null,policy_revision:e.caller?.policyRevision??null,
        correlation_id:e.correlationId,result:e.result,latency_ms:e.latencyMs??null,size:e.size??null,
        content_digest:e.contentDigest??null,created_at:r.created_at,principal_id:e.caller?.principalId??null,
        token_id:e.caller?.tokenId??null,sanitizer_version:AUDIT_SANITIZER_VERSION,reason_code:e.reasonCode??null,filter_id:e.filterId??null};
    }),
    next_offset: results.length === limit ? after + results.length : null } };
}

/** Summarize each closed-day row once; late recovery appends a new immutable summary version. */
export async function retainAudit(env: Env, now: Date): Promise<void> {
  const today = now.toISOString().slice(0,10);
  const cutoff = new Date(now.getTime() - 180 * 86400_000).toISOString();
  await env.DB.batch([
    env.DB.prepare(`INSERT INTO audit_summaries
      (day,tenant_id,namespace_id,operation,result,calls,total_latency_ms,total_size)
      SELECT substr(created_at,1,10),COALESCE(tenant_id,''),COALESCE(namespace_id,''),CASE WHEN sanitizer_version=1 THEN operation ELSE 'unknown_operation' END,
      CASE WHEN sanitizer_version=1 THEN result ELSE 'unknown_result' END,
      COUNT(*),COALESCE(SUM(CASE WHEN sanitizer_version=1 THEN latency_ms ELSE 0 END),0),COALESCE(SUM(CASE WHEN sanitizer_version=1 THEN size ELSE 0 END),0) FROM audit
      WHERE substr(created_at,1,10) < ? AND id NOT IN (SELECT audit_id FROM audit_summary_members) GROUP BY substr(created_at,1,10),tenant_id,namespace_id,
      CASE WHEN sanitizer_version=1 THEN operation ELSE 'unknown_operation' END,
      CASE WHEN sanitizer_version=1 THEN result ELSE 'unknown_result' END
      ON CONFLICT(day,tenant_id,namespace_id,operation,result) DO UPDATE SET calls=audit_summaries.calls+excluded.calls,
      total_latency_ms=audit_summaries.total_latency_ms+excluded.total_latency_ms,total_size=audit_summaries.total_size+excluded.total_size,version=audit_summaries.version+1`).bind(today),
    env.DB.prepare(`INSERT INTO audit_summary_versions
      SELECT s.day,s.tenant_id,s.namespace_id,s.operation,s.result,s.version,s.calls,s.total_latency_ms,s.total_size FROM audit_summaries s
      WHERE EXISTS (SELECT 1 FROM audit a WHERE substr(a.created_at,1,10)=s.day AND substr(a.created_at,1,10)<?
        AND COALESCE(a.tenant_id,'')=s.tenant_id AND COALESCE(a.namespace_id,'')=s.namespace_id
        AND (CASE WHEN a.sanitizer_version=1 THEN a.operation ELSE 'unknown_operation' END)=s.operation
        AND (CASE WHEN a.sanitizer_version=1 THEN a.result ELSE 'unknown_result' END)=s.result
        AND a.id NOT IN (SELECT audit_id FROM audit_summary_members))`).bind(today),
    env.DB.prepare(`INSERT INTO audit_summary_members SELECT id FROM audit WHERE substr(created_at,1,10)<?
      AND id NOT IN (SELECT audit_id FROM audit_summary_members)`).bind(today),
    env.DB.prepare('DELETE FROM audit WHERE created_at < ? AND id NOT IN (SELECT audit_id FROM audit_pins)').bind(cutoff),
  ]);
}

/** Re-apply current schemas when serving or replaying rows written by an older build. */
export function sanitizeStoredAudit(r: Record<string, any>, fallback?: Caller): AuditEntry {
  return sanitizeAudit({operation:r.operation,correlationId:r.correlation_id,result:r.result,targetId:r.target_id,
    latencyMs:r.latency_ms,size:r.size,contentDigest:r.content_digest,reasonCode:r.reason_code??undefined,filterId:r.filter_id??undefined,
    caller:r.tenant_id ? {tenantId:r.tenant_id,namespaceId:r.namespace_id,principalId:r.principal_id,tokenId:r.token_id,
      policyRevision:r.policy_revision,capabilities:[],sourceRepos:[]} : fallback ? {...fallback,principalId:r.principal_id,tokenId:r.token_id,policyRevision:r.policy_revision} : null});
}
