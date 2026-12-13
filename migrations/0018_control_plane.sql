-- Expand only. One control plane over the shared token, policy and change-feed stores.
CREATE TABLE token_lifecycle (
  token_id TEXT PRIMARY KEY REFERENCES tokens(token_id),
  predecessor_id TEXT,
  overlap_deadline TEXT,
  reason TEXT NOT NULL
);
CREATE TABLE resource_allowlist (
  tenant_id TEXT NOT NULL,
  namespace_id TEXT NOT NULL,
  principal_id TEXT NOT NULL,
  resource_class TEXT NOT NULL,
  resource_id TEXT NOT NULL,
  constraints_json TEXT NOT NULL,
  created_by TEXT NOT NULL,
  reason_code TEXT NOT NULL,
  created_at TEXT NOT NULL,
  PRIMARY KEY (tenant_id, namespace_id, principal_id, resource_class, resource_id)
);
CREATE TABLE policy_subjects (
  tenant_id TEXT NOT NULL,
  namespace_id TEXT NOT NULL,
  principal_id TEXT NOT NULL,
  PRIMARY KEY (tenant_id, namespace_id, principal_id)
);
CREATE TABLE audit_pins (
  audit_id INTEGER PRIMARY KEY REFERENCES audit(id),
  benchmark_run_id TEXT NOT NULL
);
CREATE TABLE audit_summaries (
  day TEXT NOT NULL,
  tenant_id TEXT NOT NULL,
  namespace_id TEXT NOT NULL,
  operation TEXT NOT NULL,
  result TEXT NOT NULL,
  calls INTEGER NOT NULL,
  total_latency_ms INTEGER NOT NULL,
  total_size INTEGER NOT NULL,
  PRIMARY KEY (day, tenant_id, namespace_id, operation, result)
);

-- Bootstrap only current namespace admins with explicit existing resource IDs.
-- This is a migration grant ceiling, never a wildcard or client grant. New resources need a reviewed seed migration.
INSERT OR IGNORE INTO resource_allowlist
  SELECT DISTINCT a.tenant_id,a.namespace_id,a.principal_id,'repo',r.resource_id,'{}',
    'control-plane-migration','initial_seed',strftime('%Y-%m-%dT%H:%M:%fZ','now')
  FROM tokens a JOIN (SELECT t.tenant_id,t.namespace_id,j.value AS resource_id FROM tokens t, json_each(t.source_repos) j WHERE j.value IN ('ariaxhan/fleet-mcp','ariaxhan/nexus-office','ariaxhan/the-tradition-harness','ariaxhan/kernel-claude','ariaxhan/renderstate','ariaxhan/personalsite','ariaxhan/llm-bench','ariaxhan/modelmind','ariaxhan/modelmind-site','ariaxhan/drift-station','ariaxhan/history-chronoscope','ariaxhan/living-clay')) r ON r.tenant_id=a.tenant_id AND r.namespace_id=a.namespace_id
  WHERE a.revoked_at IS NULL AND EXISTS (SELECT 1 FROM json_each(a.capabilities) WHERE value='admin')
    AND EXISTS (SELECT 1 FROM json_each(a.capabilities) WHERE value='auth:manage');
INSERT OR IGNORE INTO resource_allowlist
  SELECT DISTINCT a.tenant_id,a.namespace_id,a.principal_id,'document',r.resource_id,'{}',
    'control-plane-migration','initial_seed',strftime('%Y-%m-%dT%H:%M:%fZ','now')
  FROM tokens a JOIN (SELECT tenant_id,namespace_id,name AS resource_id FROM resources WHERE kind='doc') r ON r.tenant_id=a.tenant_id AND r.namespace_id=a.namespace_id
  WHERE a.revoked_at IS NULL AND EXISTS (SELECT 1 FROM json_each(a.capabilities) WHERE value='admin')
    AND EXISTS (SELECT 1 FROM json_each(a.capabilities) WHERE value='auth:manage');
INSERT OR IGNORE INTO resource_allowlist
  SELECT DISTINCT a.tenant_id,a.namespace_id,a.principal_id,'exemplar',r.resource_id,'{}',
    'control-plane-migration','initial_seed',strftime('%Y-%m-%dT%H:%M:%fZ','now')
  FROM tokens a JOIN (SELECT tenant_id,namespace_id,name AS resource_id FROM resources WHERE kind='exemplar') r ON r.tenant_id=a.tenant_id AND r.namespace_id=a.namespace_id
  WHERE a.revoked_at IS NULL AND EXISTS (SELECT 1 FROM json_each(a.capabilities) WHERE value='admin')
    AND EXISTS (SELECT 1 FROM json_each(a.capabilities) WHERE value='auth:manage');
INSERT OR IGNORE INTO resource_allowlist
  SELECT DISTINCT a.tenant_id,a.namespace_id,a.principal_id,'source_path',r.resource_id,'{}',
    'control-plane-migration','initial_seed',strftime('%Y-%m-%dT%H:%M:%fZ','now')
  FROM tokens a JOIN (SELECT tenant_id,namespace_id,source_repo || '/' || source_path AS resource_id FROM versions) r ON r.tenant_id=a.tenant_id AND r.namespace_id=a.namespace_id
  WHERE a.revoked_at IS NULL AND EXISTS (SELECT 1 FROM json_each(a.capabilities) WHERE value='admin')
    AND EXISTS (SELECT 1 FROM json_each(a.capabilities) WHERE value='auth:manage');
INSERT OR IGNORE INTO resource_allowlist
  SELECT DISTINCT a.tenant_id,a.namespace_id,a.principal_id,'source_db',r.resource_id,'{}',
    'control-plane-migration','initial_seed',strftime('%Y-%m-%dT%H:%M:%fZ','now')
  FROM tokens a JOIN (SELECT tenant_id,namespace_id,source_db AS resource_id FROM recall_collections WHERE source_repo='ariaxhan/fleet-mcp') r ON r.tenant_id=a.tenant_id AND r.namespace_id=a.namespace_id
  WHERE a.revoked_at IS NULL AND EXISTS (SELECT 1 FROM json_each(a.capabilities) WHERE value='admin')
    AND EXISTS (SELECT 1 FROM json_each(a.capabilities) WHERE value='auth:manage');
INSERT OR IGNORE INTO resource_allowlist
  SELECT DISTINCT a.tenant_id,a.namespace_id,a.principal_id,'lesson_collection',r.resource_id,'{}',
    'control-plane-migration','initial_seed',strftime('%Y-%m-%dT%H:%M:%fZ','now')
  FROM tokens a JOIN (SELECT tenant_id,namespace_id,source_db AS resource_id FROM recall_collections WHERE source_repo='ariaxhan/fleet-mcp') r ON r.tenant_id=a.tenant_id AND r.namespace_id=a.namespace_id
  WHERE a.revoked_at IS NULL AND EXISTS (SELECT 1 FROM json_each(a.capabilities) WHERE value='admin')
    AND EXISTS (SELECT 1 FROM json_each(a.capabilities) WHERE value='auth:manage');
INSERT OR IGNORE INTO resource_allowlist
  SELECT DISTINCT a.tenant_id,a.namespace_id,a.principal_id,'session',r.resource_id,'{}',
    'control-plane-migration','initial_seed',strftime('%Y-%m-%dT%H:%M:%fZ','now')
  FROM tokens a JOIN (SELECT tenant_id,namespace_id,session AS resource_id FROM handoff_sessions) r ON r.tenant_id=a.tenant_id AND r.namespace_id=a.namespace_id
  WHERE a.revoked_at IS NULL AND EXISTS (SELECT 1 FROM json_each(a.capabilities) WHERE value='admin')
    AND EXISTS (SELECT 1 FROM json_each(a.capabilities) WHERE value='auth:manage');
INSERT OR IGNORE INTO resource_allowlist
  SELECT DISTINCT a.tenant_id,a.namespace_id,a.principal_id,'checkpoint',r.resource_id,'{}',
    'control-plane-migration','initial_seed',strftime('%Y-%m-%dT%H:%M:%fZ','now')
  FROM tokens a JOIN (SELECT tenant_id,namespace_id,checkpoint_id AS resource_id FROM handoff_checkpoint_state) r ON r.tenant_id=a.tenant_id AND r.namespace_id=a.namespace_id
  WHERE a.revoked_at IS NULL AND EXISTS (SELECT 1 FROM json_each(a.capabilities) WHERE value='admin')
    AND EXISTS (SELECT 1 FROM json_each(a.capabilities) WHERE value='auth:manage');

-- Transaction-local authorization assertions abort the entire D1 batch on a stale grant.
CREATE TABLE control_plane_assertion (value INTEGER NOT NULL CHECK(value=1));
ALTER TABLE audit ADD COLUMN sanitizer_version INTEGER NOT NULL DEFAULT 0;
ALTER TABLE audit ADD COLUMN reason_code TEXT;
ALTER TABLE audit ADD COLUMN filter_id TEXT;
ALTER TABLE audit_recovery ADD COLUMN sanitizer_version INTEGER NOT NULL DEFAULT 0;
ALTER TABLE audit_recovery ADD COLUMN reason_code TEXT;
ALTER TABLE audit_recovery ADD COLUMN filter_id TEXT;
-- Incremental summary membership survives raw pruning; late completion recovery creates a new summary version.
ALTER TABLE audit_summaries ADD COLUMN version INTEGER NOT NULL DEFAULT 1;
CREATE TABLE audit_summary_members (audit_id INTEGER PRIMARY KEY);
CREATE TABLE audit_summary_versions (
  day TEXT NOT NULL, tenant_id TEXT NOT NULL, namespace_id TEXT NOT NULL,
  operation TEXT NOT NULL, result TEXT NOT NULL, version INTEGER NOT NULL,
  calls INTEGER NOT NULL, total_latency_ms INTEGER NOT NULL, total_size INTEGER NOT NULL,
  PRIMARY KEY(day,tenant_id,namespace_id,operation,result,version)
);
