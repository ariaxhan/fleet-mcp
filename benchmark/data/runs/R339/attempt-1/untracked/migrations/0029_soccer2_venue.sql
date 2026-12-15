-- Gathering of strangers: gate-free capture with photos reviewed only in the
-- private admin moderation board. Events always expose a public board, so this
-- client must be a venue. Frames will be registered separately in the admin panel.
INSERT OR IGNORE INTO venues (
  venue_id, slug, name, tz, salt_secret_name, primary_color,
  public_board, consent_required
) VALUES (
  '01KSOCCER2VENUE000000000001',
  'soccer2',
  'Soccer 2',
  'America/Los_Angeles',
  'OUR4CUTS_VENUE_SALT_SOCCER2',
  '#FFD700',
  0,
  0
);
