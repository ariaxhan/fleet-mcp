-- Expand only. Handoff in full (issue #25), PRD 3.2. Replaces the scaffold-only coordinator state.
-- A session holds the monotonic fencing generation; every attempt start takes the next one.
CREATE TABLE handoff_sessions (
  tenant_id TEXT NOT NULL, namespace_id TEXT NOT NULL, session TEXT NOT NULL,
  task TEXT NOT NULL,
  status TEXT NOT NULL CHECK (status IN ('active', 'completed', 'abandoned', 'dead')),
  fence INTEGER NOT NULL DEFAULT 0,
  attempt_count INTEGER NOT NULL DEFAULT 0,
  checkpoint_count INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL, updated_at TEXT NOT NULL,
  PRIMARY KEY (tenant_id, namespace_id, session)
);
-- Stable attempt id: <session>#<n>, never reused, never renumbered.
CREATE TABLE handoff_attempts (
  tenant_id TEXT NOT NULL, namespace_id TEXT NOT NULL, session TEXT NOT NULL,
  attempt_n INTEGER NOT NULL, attempt_id TEXT NOT NULL,
  worker TEXT NOT NULL, fence INTEGER NOT NULL,
  state TEXT NOT NULL CHECK (state IN ('running', 'completed', 'failed', 'cancelled', 'superseded')),
  superseded_by TEXT, cancel_reason TEXT, outcome TEXT, summary TEXT,
  started_at TEXT NOT NULL, ended_at TEXT,
  PRIMARY KEY (tenant_id, namespace_id, session, attempt_n)
);
CREATE UNIQUE INDEX handoff_attempt_id ON handoff_attempts (tenant_id, namespace_id, attempt_id);
-- Immutable checkpoints carrying the fence they were written under, pinned versions and per-source watermarks.
CREATE TABLE handoff_checkpoint_state (
  tenant_id TEXT NOT NULL, namespace_id TEXT NOT NULL, session TEXT NOT NULL,
  checkpoint_n INTEGER NOT NULL, checkpoint_id TEXT NOT NULL,
  attempt_id TEXT NOT NULL, fence INTEGER NOT NULL,
  state TEXT NOT NULL, pins TEXT NOT NULL, watermarks TEXT NOT NULL, note TEXT,
  saved_at TEXT NOT NULL,
  PRIMARY KEY (tenant_id, namespace_id, session, checkpoint_n)
);
CREATE UNIQUE INDEX handoff_checkpoint_id ON handoff_checkpoint_state (tenant_id, namespace_id, checkpoint_id);
