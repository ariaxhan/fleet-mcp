-- Expand only. Recall in full (issue #20). Existing migrations stay immutable.
-- Presence (status: active | removed) stays separate from moderation so a Studio sync never undoes a quarantine.
ALTER TABLE recall_lessons ADD COLUMN moderation TEXT NOT NULL DEFAULT 'active' CHECK (moderation IN ('active', 'flagged', 'quarantined'));
ALTER TABLE recall_lessons ADD COLUMN moderation_reason TEXT;
ALTER TABLE recall_lessons ADD COLUMN version INTEGER NOT NULL DEFAULT 1;
-- origin: 'sync' rows mirror the Studio store; 'learn' rows are D1-first and survive a sync until their twin arrives.
ALTER TABLE recall_lessons ADD COLUMN origin TEXT NOT NULL DEFAULT 'sync' CHECK (origin IN ('sync', 'learn'));
ALTER TABLE recall_lessons ADD COLUMN sync_status TEXT NOT NULL DEFAULT 'ok' CHECK (sync_status IN ('pending_sync', 'ok', 'failed'));
ALTER TABLE recall_lessons ADD COLUMN writeback_job_id TEXT;
ALTER TABLE recall_lessons ADD COLUMN source TEXT;
ALTER TABLE recall_lessons ADD COLUMN author TEXT;
ALTER TABLE recall_lessons ADD COLUMN idempotency_key TEXT;
ALTER TABLE recall_lessons ADD COLUMN updated_at TEXT;
CREATE UNIQUE INDEX recall_lessons_idem ON recall_lessons (tenant_id, namespace_id, source_db, idempotency_key) WHERE idempotency_key IS NOT NULL;
CREATE INDEX recall_lessons_writeback ON recall_lessons (writeback_job_id) WHERE writeback_job_id IS NOT NULL;

-- Append-only moderation log: who, what, why. Never edited.
CREATE TABLE recall_moderation_log (
  seq INTEGER PRIMARY KEY AUTOINCREMENT,
  tenant_id TEXT NOT NULL, namespace_id TEXT NOT NULL, source_db TEXT NOT NULL,
  lesson_id TEXT NOT NULL, action TEXT NOT NULL, from_state TEXT NOT NULL, to_state TEXT NOT NULL,
  reason TEXT NOT NULL, principal_id TEXT NOT NULL, idempotency_key TEXT, version INTEGER NOT NULL, at TEXT NOT NULL
);
CREATE UNIQUE INDEX recall_moderation_idem ON recall_moderation_log (tenant_id, namespace_id, source_db, idempotency_key) WHERE idempotency_key IS NOT NULL;
