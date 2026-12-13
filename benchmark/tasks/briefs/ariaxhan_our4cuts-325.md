## What happened
The Appreciation Night branded order (2026-11-19) uploaded a landscape cover (3000x1984). The booth standby screen renders it with .ambient-image at width 100 percent, height 100 percent, object-fit cover, inside a full-screen portrait container, so a landscape cover is zoomed about 2.3x and its sides cropped off. The customer-facing result looked completely too big. The order form recommends 1080x1920 portrait, but nothing enforces or adapts to it.

Immediate fix applied by main (2026-11-19 evening): rebuilt this event's standby file as a 1080x2340 portrait canvas with the full design centered on black, re-uploaded to venues/appreciation-night-0cff8afb/standby.jpg, verified live (1080x2340). The original landscape file is untouched at its orders upload key.

## Fix needed
- Render the ambient/standby image so any aspect ratio shows fully (for example object-fit contain on the black standby background), verified on a phone-width portrait viewport with a landscape cover.
- Consider normalizing cover uploads to portrait at order time, or warning when the uploaded cover is not portrait.

## Acceptance
- [ ] A landscape cover displays fully on the phone standby screen, nothing cropped or zoomed
- [ ] A portrait cover still fills the screen as before
- [ ] Verified on the live booth with a landscape cover, phone-width screenshot

