Six-lens adversarial review before the June 14 live event surfaced verified defects:

**Cross-guest correctness/privacy (booth client):**
- resetToLanding never stops Session.recorder — an aborted capture orphans a live MediaRecorder whose ondataavailable pushes into the NEXT guest's chunk array (cross-guest video bleed).
- Upload-failure screen has no idle timer: a walked-away failed upload leaves the prior guest's photos + retry button armed for the next guest.
- saveAndShare lacks a captureRunning/empty-photos guard (Redo→Save race seals a junk session).
- startShareArtifacts reads Session.sessionId live at upload time — late gif/story artifacts get tagged with the next guest's session.
- #strip-img object URL never revoked on reset (full-res blob retained per walk-away).

**Board scalability (the event-killer):**
- /api/board does a full-bucket R2 list per poll, no-store, per viewer × 15s — and the public poll reads only page 1, so once the bucket crosses 1000 objects (one busy event = 2-4 objects/guest) the live board silently stops updating.
- Board client only prepends — moderated (hidden) photos never leave a long-running projector; DOM grows unbounded over hours.

**Guest share page:**
- /result never loads i18n.js — complete ko/es translations exist but every guest sees English.
- No in-app webview (KakaoTalk/Instagram) handling: save silently no-ops and still shows a "saved" toast.
- No double-tap guard on save; Promise.all aborts photo-save when only the video fetch fails; artifact poll has no visibility pause and no end-state message.

**Resilience:**
- compose() silently ships a brand-less strip when the frame PNG fetch fails (no retry, no error).
- frames-v.js module cache never invalidates — mid-event frame re-provision can't reach a live iPad without manual reload.
- No navigator.storage.persist() / quota-exceeded visibility on the IDB upload queue.