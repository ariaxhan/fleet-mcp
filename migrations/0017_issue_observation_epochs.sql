-- Invalidation must survive even when no snapshot head has been published yet.
CREATE TABLE issue_invalidation_epochs (
 tenant_id TEXT NOT NULL, namespace_id TEXT NOT NULL, repo TEXT NOT NULL,
 number INTEGER NOT NULL, epoch INTEGER NOT NULL DEFAULT 0,
 PRIMARY KEY (tenant_id,namespace_id,repo,number)
);
