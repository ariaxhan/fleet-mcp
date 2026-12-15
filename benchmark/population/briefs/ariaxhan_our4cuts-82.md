Overnight forge cycle 2 swept fresh ground (share-asset encoders, upload/IDB queue under burst, structural integration). Verified findings:

**CRITICAL — silent photo loss:** a queued binary upload record was fatal-dropped from IDB on ANY 4xx. Over a long event the session row can be cron-purged, so a queued photo's retry hits 401 → dropped forever. Now only 400/413 (unfixable) drop a photo; 401/403/404/409 stay queued for reprocess.

**HIGH — queue races:** send() and reprocess() weren't single-flight → duplicate uploads + flush()/pendingCount() under-reporting on a reload+live-capture overlap. session/complete 409 (already-sealed) was error-looped instead of treated as idempotent success.

**Share-asset memory:** loadImage had no timeout → a stalled venue logo fetch stranded the 1080x1920 story canvas un-collected (one per guest → tab OOM). GIF quantize monopolized the main thread (next-guest countdown jank) and never freed its work canvas.

**Structural:** stale _meta/frames/build-pava.mjs would upload wrong art to wrong R2 keys if re-run (canonical tool is provision-booth.mjs; live pava art verified serving). Cartographer confirmed R2 key format agrees across all components — no invisible-photo mismatch.

Regression tests: BR7 (401 keeps the photo), BR8 (400 drops it).