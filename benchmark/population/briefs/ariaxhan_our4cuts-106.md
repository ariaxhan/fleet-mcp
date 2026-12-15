## Description

Set up a new World Cup venue with an admin-only moderation board. The booth should be publicly accessible at `/v/worldcup/`, but the board at `/v/worldcup/board` should only be visible to authenticated administrators.

## Requirements

- Create World Cup venue in D1
- Board visibility restricted via `public_board = 0` flag
- Only authenticated admins can access the board
- Booth captures work normally for public users

## Definition of Done

- [x] Venue created with correct configuration
- [x] Migration applied to D1
- [x] Board endpoint respects `public_board` setting
- [x] Admin access verified