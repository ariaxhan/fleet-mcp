-- Expand only. Full shared core (issue #17), PRD 7.5. Existing migrations stay immutable.
-- Recoverable outbox: retry bookkeeping so a failed copy never blocks later events and is never lost.
ALTER TABLE outbox ADD COLUMN attempts INTEGER NOT NULL DEFAULT 0;
ALTER TABLE outbox ADD COLUMN next_attempt_at TEXT;
ALTER TABLE outbox ADD COLUMN last_error TEXT;
CREATE INDEX outbox_pending ON outbox (applied_at, next_attempt_at, seq);

-- Computed results keyed by complete identity (7.5.1). A forced rerun is a distinct row (own run_id).
CREATE TABLE computed_results (
  run_id TEXT PRIMARY KEY,
  tenant_id TEXT NOT NULL,
  namespace_id TEXT NOT NULL,
  result_class TEXT NOT NULL,
  identity_hash TEXT NOT NULL,
  identity TEXT NOT NULL,
  result TEXT NOT NULL,
  forced INTEGER NOT NULL DEFAULT 0,
  computed_at TEXT NOT NULL,
  source_observed_at TEXT NOT NULL,
  last_validated_at TEXT NOT NULL
);
CREATE INDEX computed_results_identity ON computed_results (tenant_id, namespace_id, identity_hash, computed_at);

-- Single-flight leases and monotonic fencing tokens live in D1, never in KV (7.5.4, 7.5.6).
CREATE TABLE fences (
  scope TEXT PRIMARY KEY,
  token INTEGER NOT NULL
);
CREATE TABLE cache_leases (
  tenant_id TEXT NOT NULL,
  namespace_id TEXT NOT NULL,
  identity_hash TEXT NOT NULL,
  holder TEXT NOT NULL,
  fence INTEGER NOT NULL,
  expires_at TEXT NOT NULL,
  PRIMARY KEY (tenant_id, namespace_id, identity_hash)
);

-- Durable reconciliation outbox for completed effects whose completion audit row failed (PRD 6.x audit).
CREATE TABLE audit_recovery (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  tenant_id TEXT, namespace_id TEXT, principal_id TEXT, token_id TEXT,
  operation TEXT NOT NULL, target_id TEXT, policy_revision INTEGER,
  correlation_id TEXT NOT NULL, result TEXT NOT NULL,
  latency_ms INTEGER, size INTEGER, content_digest TEXT,
  created_at TEXT NOT NULL,
  resolved_at TEXT
);
