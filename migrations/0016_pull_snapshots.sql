-- Durable PR observations and reconciliation coverage, separate from issue payloads.
CREATE TABLE pull_snapshots (
 tenant_id TEXT NOT NULL, namespace_id TEXT NOT NULL, repo TEXT NOT NULL,
 number INTEGER NOT NULL, version INTEGER NOT NULL, content_hash TEXT NOT NULL,
 body TEXT NOT NULL, source_observed_at TEXT NOT NULL, computed_at TEXT NOT NULL,
 PRIMARY KEY (tenant_id, namespace_id, repo, number, version)
);
CREATE TABLE pull_heads (
 tenant_id TEXT NOT NULL, namespace_id TEXT NOT NULL, repo TEXT NOT NULL,
 number INTEGER NOT NULL, version INTEGER NOT NULL, invalidated INTEGER NOT NULL DEFAULT 0,
 source_observed_at TEXT NOT NULL, invalidation_epoch INTEGER NOT NULL DEFAULT 0,
 PRIMARY KEY (tenant_id, namespace_id, repo, number)
);
CREATE TABLE pull_coverage (
 tenant_id TEXT NOT NULL, namespace_id TEXT NOT NULL, repo TEXT NOT NULL,
 covered_through TEXT NOT NULL, reconciled_at TEXT NOT NULL,
 PRIMARY KEY (tenant_id, namespace_id, repo)
);
