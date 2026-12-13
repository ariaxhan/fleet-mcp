-- Principal-owned machine and credential profile registry. Enrollment is an admin operation.
CREATE TABLE preflight_accounts (
  account_id TEXT NOT NULL,
  principal_id TEXT NOT NULL,
  tenant_id TEXT NOT NULL,
  namespace_id TEXT NOT NULL,
  machine_id TEXT NOT NULL REFERENCES machines(machine_id),
  credential_profile_id TEXT NOT NULL,
  PRIMARY KEY (tenant_id, namespace_id, principal_id, account_id)
);
