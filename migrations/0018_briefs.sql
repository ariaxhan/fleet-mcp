-- Brief bodies use the shared immutable version registry and content store.
-- Run sequence is independent from the brief body version.
CREATE TABLE brief_heads (
 tenant_id TEXT NOT NULL, namespace_id TEXT NOT NULL, id TEXT NOT NULL,
 current_version INTEGER NOT NULL, source_repo TEXT NOT NULL, source_ref TEXT,
 state TEXT NOT NULL DEFAULT 'open' CHECK(state IN ('open','done','retired')),
 PRIMARY KEY(tenant_id, namespace_id, id)
);
CREATE TABLE brief_runs (
 tenant_id TEXT NOT NULL, namespace_id TEXT NOT NULL, brief_id TEXT NOT NULL,
 n INTEGER NOT NULL, brief_version INTEGER NOT NULL,
 outcome TEXT NOT NULL CHECK(outcome IN ('done','failed','blocked','machine','preempted','retired')),
 summary TEXT NOT NULL, duration_s REAL NOT NULL CHECK(duration_s >= 0),
 worker TEXT NOT NULL, lesson_ids TEXT NOT NULL, bench_session TEXT, created_at TEXT NOT NULL,
 PRIMARY KEY(tenant_id, namespace_id, brief_id, n),
 FOREIGN KEY(tenant_id, namespace_id, brief_id) REFERENCES brief_heads(tenant_id, namespace_id, id)
);
