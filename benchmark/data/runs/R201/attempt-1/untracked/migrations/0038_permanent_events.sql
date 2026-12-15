-- Permanent events are exempt from automated event lifecycle transitions.
-- Independent of expires_at: legacy/repair deadlines must never retire them.
ALTER TABLE events ADD COLUMN is_permanent INTEGER NOT NULL DEFAULT 0
  CHECK (is_permanent IN (0, 1));

UPDATE events SET is_permanent = 1 WHERE slug = 'bridgeone';
