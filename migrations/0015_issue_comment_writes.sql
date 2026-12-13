-- External writes reserve their key before contacting GitHub. Pending keys never expire.
CREATE TABLE issue_comment_writes (
 tenant_id TEXT NOT NULL, namespace_id TEXT NOT NULL, token_id TEXT NOT NULL,
 idempotency_key TEXT NOT NULL, request_hash TEXT NOT NULL, repo TEXT NOT NULL,
 number INTEGER NOT NULL, marker TEXT NOT NULL, result TEXT, created_at TEXT NOT NULL,
 PRIMARY KEY (tenant_id, namespace_id, token_id, idempotency_key)
);
