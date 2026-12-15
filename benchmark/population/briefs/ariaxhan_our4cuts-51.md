## Want
Add an Instagram button to the booth's post-capture share surface (`public/assets/result.js`) that gets the guest into the Instagram app with their strip.

## Constraint (why it's two-step)
Instagram has **no web intent** that pre-loads a photo into the composer from a browser, and the Stories "background image" sharing API only works from a **registered native app** — not mobile web. So a true one-tap "post my strip" is impossible from the web booth.

## Approach
Two-step button: **save the strip to the camera roll** (reuse the existing `saveToCameraRoll` Web Share path), then **deep-link into the Instagram app** so the guest picks the just-saved photo from their gallery. Lands on the Story camera.

- iOS: `instagram://story-camera`, with a timed fallback to `https://www.instagram.com` if the app isn't installed (cancelled on `pagehide` when the app does open).
- Android: `intent://story-camera#Intent;package=com.instagram.android;scheme=instagram;...;end` with `browser_fallback_url`.
- Desktop: opens instagram.com in a new tab.

## Files
- `public/assets/result.js` — button markup + handlers
- `public/assets/share.css` — `.share-btn--ig` gradient (already present)
- `public/v/i18n/{en,ko,es}.json` — `result.instagram` label
- cache-bust `result.js?v=` in `public/result.html` + `public/v/_shell.html`