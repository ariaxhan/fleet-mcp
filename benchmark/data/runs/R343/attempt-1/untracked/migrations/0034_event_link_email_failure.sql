-- Durable diagnostics for paid orders after webhook retries are exhausted.
-- Cleared when a subsequent booth-link send succeeds. No provider text/PII.
ALTER TABLE events ADD COLUMN link_email_failed_at TEXT;
ALTER TABLE events ADD COLUMN link_email_failure_status INTEGER;
