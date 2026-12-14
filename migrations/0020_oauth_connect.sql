-- OAuth connect for hosted MCP clients (muse-asks#125): no pasted token.
-- A grant is armed by an admin caller, consumed once by an owner approval, and issues an ordinary audited token.
CREATE TABLE oauth_clients (
  client_id TEXT PRIMARY KEY,
  client_name TEXT,
  redirect_uris TEXT NOT NULL,
  secret_hash TEXT,
  created_at TEXT NOT NULL
);
CREATE TABLE oauth_grants (
  grant_id TEXT PRIMARY KEY,
  caller TEXT NOT NULL,
  spec TEXT NOT NULL,
  expires_at TEXT NOT NULL,
  consumed_at TEXT,
  consumed_client TEXT
);
CREATE TABLE oauth_codes (
  code_hash TEXT PRIMARY KEY,
  grant_id TEXT NOT NULL,
  client_id TEXT NOT NULL,
  redirect_uri TEXT NOT NULL,
  challenge TEXT NOT NULL,
  expires_at TEXT NOT NULL,
  used_at TEXT
);
