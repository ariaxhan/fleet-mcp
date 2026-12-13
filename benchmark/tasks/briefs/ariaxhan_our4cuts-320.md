## The contradiction

The purchase welcome email (purchaseWelcome in
functions/lib/email-templates.js) tells every buyer, in all three locales
and for both event and venue orders:

"In Safari, use Share then Add to Home Screen so it runs full-screen with
no address bar."

The repo's own rules forbid exactly this:

- .claude/CLAUDE.md section 1b: operator docs must never say Add to Home
  Screen - standalone mode re-prompts for camera permission on every cold
  launch.
- The booth shell (public/v/_shell.html) sets
  apple-mobile-web-app-capable: no, with a comment explaining why.
- The manifest sets display: browser.

So the email both (a) instructs the buyer into the broken flow the codebase
deliberately blocks, and (b) promises full-screen, which does not happen.

## Acceptance

- [ ] No welcome email (any locale, event or venue) tells the buyer to Add to
      Home Screen; the step instead says to keep the booth open in a Safari tab
- [ ] The email no longer promises full-screen / no-address-bar behavior
- [ ] A test asserts the phrase is absent from every purchaseWelcome variant
      (so the copy cannot regress silently)

