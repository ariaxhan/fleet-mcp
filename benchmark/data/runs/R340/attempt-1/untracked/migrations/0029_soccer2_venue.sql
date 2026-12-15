-- Soccer gathering: strangers' photos are reviewed only in the admin panel.
-- Use a venue because events always expose a public board. Disable the consent
-- gate for an event-like capture flow. Frames are registered separately in admin.
INSERT INTO venues (
  venue_id, slug, name, tz, salt_secret_name, public_board, consent_required
) VALUES (
  '01KSOCCER2VENUE000000000001',
  'soccer2',
  'Soccer 2',
  'America/Los_Angeles',
  'OUR4CUTS_VENUE_SALT_SOCCER2',
  0,
  0
);
