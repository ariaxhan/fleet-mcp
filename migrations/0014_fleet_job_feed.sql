-- Job state is authoritative. Triggers keep every committed transition and its
-- recoverable notification in the same transaction, including expiry and retries.
ALTER TABLE change_events ADD COLUMN job_status TEXT;

CREATE TRIGGER connector_job_created AFTER INSERT ON connector_jobs BEGIN
  INSERT INTO change_events (tenant_id, namespace_id, kind, name, version, change_kind,
    source_repo, actor_principal_id, created_at, source_observed_at, job_status)
  VALUES (NEW.tenant_id, NEW.namespace_id, 'connector_job', NEW.job_id, 1, 'created',
    COALESCE(json_extract(NEW.params_json, '$.repo'), ''), 'sidecar', NEW.updated_at, NEW.source_observed_at, NEW.status);
  INSERT INTO outbox (seq) VALUES (last_insert_rowid());
END;

CREATE TRIGGER connector_job_transition AFTER UPDATE OF status ON connector_jobs
WHEN OLD.status <> NEW.status BEGIN
  INSERT INTO change_events (tenant_id, namespace_id, kind, name, version, change_kind,
    source_repo, actor_principal_id, created_at, source_observed_at, job_status)
  VALUES (NEW.tenant_id, NEW.namespace_id, 'connector_job', NEW.job_id,
    (SELECT COALESCE(MAX(version), 0) + 1 FROM change_events
      WHERE tenant_id = NEW.tenant_id AND namespace_id = NEW.namespace_id
        AND kind = 'connector_job' AND name = NEW.job_id), 'updated',
    COALESCE(json_extract(NEW.params_json, '$.repo'), ''), 'sidecar', NEW.updated_at, NEW.source_observed_at, NEW.status);
  INSERT INTO outbox (seq) VALUES (last_insert_rowid());
END;
