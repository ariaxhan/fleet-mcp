Two related guest-facing board improvements (Aria, 2026-06-17).

## 1. Board countdown timer
Show guests how long a board stays up before it closes, so they save their photos in time. Event boards close at `purge_at` (= `expires_at` + 48h grace, per cron sweep). Surface that as a live countdown in the board header. Hidden for non-expiring boards (venues, church's far-future expiry).

## 2. Self-service photo removal
Let a guest remove their OWN photo from the public board. Device-verified: a removal is authorized only if a completed `sessions` row links that photo's media id to the requester's `device_id` (never trust the client's claim). **Non-destructive** — reuses the existing admin hide mechanism (`venue:id` → hiddenStrips), so the strip drops off the board but stays on the guest's phone/QR and is admin-restorable. Surfaced on the share/result page and on the board for the viewer's own strips. Clear copy. Visitor-id parity is a fast-follow once the coupon branch lands (visitor_id isn't photo-linked in schema yet).

## Acceptance
- [ ] Board shows an accurate 'closes in Xd Yh' countdown for events; nothing for non-expiring boards
- [ ] A guest can remove a strip they took; it leaves the board within the poll window
- [ ] Removal is rejected for a device that didn't take the strip (403)
- [ ] Removal never deletes R2 bytes (admin can restore)
- [ ] Regression test: device removes own strip → drops off /api/board; wrong device → blocked