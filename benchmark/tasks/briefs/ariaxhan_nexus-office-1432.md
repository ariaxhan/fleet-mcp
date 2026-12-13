Owner: Nexus Office chat.

In one line: The Browse repo list fetches the registered-repo list once and caches it, re-fetching only when something changes, instead of re-reading available repos on every open.

Goal: Opening Browse is fast and cheap. The registered-repo list is pulled once, cached locally, and re-fetched only on a registry change, a manual refresh, or a conditional request (ETag) that reports a change. No full re-read on every open. The rows stay tappable to the repo detail view built in nexus-office #1407.

Why: Aria, Dec 3 09:07 PT, main chat: the repo view says it is reading available repos; she asked if that costs time or API load and wants a more efficient way, pull once and only repull when something changes. She also found (Dec 3 09:08 PT) that the repo rows are not tappable on her phone, so this work verifies the tap-through from #1407 on the live app while it touches the same view.

## Acceptance

- [ ] The registered-repo list is fetched once and cached; opening Browse does not re-read it
- [ ] Re-fetch happens only on registry change, manual refresh, or a conditional request reporting a change
- [ ] The "reading available repos" state does not appear on every open
- [ ] Every registered repo row is tappable and opens its full detail view (files, details, commit history, open issues, closed issues, PRs), verified on the app with ModelMind
- [ ] Only registered repos are listed, not every repo
- [ ] Verified on the app
