-- soccer2 now uses the event timer with admin-only photos (requires 0030).
-- Start remains an explicit admin action: no countdown or purge until then.
-- Keep the slug and historical venue sessions intact; custom frames follow
-- the live owner. D1 applies the migration atomically.

INSERT INTO events (
  event_id, slug, name, title, logo_r2_key, primary_color, default_lang,
  status, duration_hrs, public_board, text_overlays, coupon_enabled
)
SELECT '01KVPPGZYF6H3SYRTB96SW8Z1F', slug, name, title, logo_r2_key,
       primary_color, 'en', 'pending', 48, 0, text_overlays, coupon_enabled
  FROM venues
 WHERE slug = 'soccer2' AND soft_deleted_at IS NULL
   AND NOT EXISTS (SELECT 1 FROM events WHERE slug = 'soccer2');

-- Also handle a previously converted/retired event. Guard on the live venue
-- so re-running after Start cannot reset an event already in progress.
UPDATE events
   SET soft_deleted_at = NULL, status = 'pending', duration_hrs = 48,
       public_board = 0, started_at = NULL, expires_at = NULL,
       purge_at = NULL, warning_sent_at = NULL, expiry_email_sent_at = NULL
 WHERE slug = 'soccer2'
   AND EXISTS (SELECT 1 FROM venues
                WHERE slug = 'soccer2' AND soft_deleted_at IS NULL);

UPDATE frames
   SET event_id = (SELECT event_id FROM events WHERE slug = 'soccer2'),
       venue_id = NULL
 WHERE venue_id = (SELECT venue_id FROM venues WHERE slug = 'soccer2')
   AND EXISTS (SELECT 1 FROM events
                WHERE slug = 'soccer2' AND soft_deleted_at IS NULL);

-- resolveClient checks venues first: retire it only after the event exists.
UPDATE venues
   SET soft_deleted_at = datetime('now')
 WHERE slug = 'soccer2' AND soft_deleted_at IS NULL
   AND EXISTS (SELECT 1 FROM events
                WHERE slug = 'soccer2' AND soft_deleted_at IS NULL);
