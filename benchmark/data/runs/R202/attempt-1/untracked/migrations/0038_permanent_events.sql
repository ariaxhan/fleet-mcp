-- Permanent test events are exempt from the hourly lifecycle sweep.
-- Deliberately separate from sessions.is_test (pre-event customer test runs).
ALTER TABLE events ADD COLUMN is_permanent INTEGER NOT NULL DEFAULT 0
  CHECK (is_permanent IN (0, 1));

UPDATE events SET is_permanent = 1 WHERE slug = 'bridgeone';
