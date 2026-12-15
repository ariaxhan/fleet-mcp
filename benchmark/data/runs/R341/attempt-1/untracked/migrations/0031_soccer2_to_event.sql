-- soccer2 now uses the event timer, with admin-only photo review (#156).
-- Leave it pending: admin Start sets started_at and expires_at (+48 hours).
-- Keep the slug stable for existing photo/share URLs. The migration runner
-- applies this statement list atomically; retire the venue so it cannot shadow
-- the event in the venue-first resolver. Historical sessions stay intact.
INSERT INTO events (
  event_id, slug, name, title, logo_r2_key, primary_color, text_overlays,
  default_lang, status, duration_hrs, public_board
)
SELECT
  '01KVPPGZYF6H3SYRTB96SW8Z1G', slug, name, title, logo_r2_key,
  primary_color, text_overlays, 'en', 'pending', 48, 0
FROM venues
WHERE slug = 'soccer2'
  AND NOT EXISTS (SELECT 1 FROM events WHERE slug = 'soccer2');

-- Do not reset a running countdown if this migration is replayed.
UPDATE events
   SET public_board = 0, duration_hrs = 48, soft_deleted_at = NULL
 WHERE slug = 'soccer2';

-- Transfer custom frames without turning them into global frames.
UPDATE frames
   SET event_id = (SELECT event_id FROM events WHERE slug = 'soccer2'),
       venue_id = NULL
 WHERE venue_id = (SELECT venue_id FROM venues WHERE slug = 'soccer2')
   AND EXISTS (SELECT 1 FROM events WHERE slug = 'soccer2');

-- Preserve operator access under the new client type, including existing grants.
INSERT OR IGNORE INTO client_access (
  email, client_type, client_slug, granted_by, created_at
)
SELECT email, 'event', client_slug, granted_by, created_at
  FROM client_access
 WHERE client_type = 'venue' AND client_slug = 'soccer2'
   AND EXISTS (SELECT 1 FROM events WHERE slug = 'soccer2');

DELETE FROM client_access
 WHERE client_type = 'venue' AND client_slug = 'soccer2'
   AND EXISTS (SELECT 1 FROM events WHERE slug = 'soccer2');

UPDATE venues
   SET soft_deleted_at = datetime('now'), public_board = 0
 WHERE slug = 'soccer2' AND soft_deleted_at IS NULL
   AND EXISTS (SELECT 1 FROM events WHERE slug = 'soccer2');
