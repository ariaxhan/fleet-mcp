-- Exact external targets, provisioned by the control plane. Missing grants deny access.
CREATE TABLE verify_target_grants (
  tenant_id TEXT NOT NULL,
  namespace_id TEXT NOT NULL,
  token_id TEXT NOT NULL,
  source_repo TEXT NOT NULL,
  provider TEXT NOT NULL,
  deployment_id TEXT NOT NULL,
  url TEXT NOT NULL DEFAULT '',
  PRIMARY KEY (tenant_id, namespace_id, token_id, provider, deployment_id, url)
);
