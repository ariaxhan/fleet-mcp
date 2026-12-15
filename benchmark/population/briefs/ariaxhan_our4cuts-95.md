On /result (after QR scan), optionally show an our4cuts referral coupon under the video.

**Scope (locked with Aria):**
- Per-booth toggle `coupon_enabled` (venues+events), **off by default**.
- Coupon is for our4cuts itself — copy invites registering a venue, event, organization, or club (org/club = copy only).
- Stable `visitor_id` localStorage → **one code per phone/browser** (new `coupon_claims` table).
- Display+track only (manual redemption for now). Server-authoritative `/api/coupon` reads the flag; never trust client.
- Rendered under `<video id=clip>`.

Acceptance: toggle on → coupon shows with stable code; same device → same code; default off → nothing.