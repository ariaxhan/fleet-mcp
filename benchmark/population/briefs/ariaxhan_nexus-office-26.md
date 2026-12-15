❓ **Needs a decision:** say go on M0 and the pipeline unparks for that one milestone

**In one line:** the cloud room comes down; a local server on the Mac becomes the only door, a SwiftUI app is the face, the phone reaches the door over Tailscale, and the harness stays the brain. Grok Bot is the target look.

| | |
|---|---|
| Torn down | Worker, D1, login, tokens, the 3D scene |
| Kept | everything under `client/`, the harness, the issue pipeline |
| Order | one milestone at a time, each merged and looked at before the next starts |
| Total | about 70 agent hours; M5 re-estimated after its de-risk CLI |

```mermaid
flowchart LR
  subgraph mac[the Mac, always on]
    App[SwiftUI app] -->|poll| S[office serve :8790<br/>the only door]
    S --> H[harness :8787<br/>the brain]
    S --> G[GitHub]
    P[issue pipeline] --> G
  end
  Phone[iPhone] -->|tailscale serve| S
  G -.->|M4 mailbox| P
  H -.->|M5| CU[hands]
```

| milestone | usable when | issue |
|---|---|---|
| M0 the local door | `curl :8790/api/world` is the room, no cloud | #20 |
| M1 the Mac app | a gate answered from the app, web UI deleted | #21 |
| M2 the phone | a gate answered from the sofa, strangers get 403 | #22 |
| M3 the team | Chief, Inbox, Release, Research with their own threads | #23 |
| M4 triggers, not timers | an issue comment starts a lane inside a minute | #24 |
| M5 hands | "open TextEdit, type hello, save it", one hotkey stops it | #25 |

Three rules carry over untouched: a gate is never hidden, hidden is never silent, an answer names the question id it answers.

**Needs Aria**
- [ ] Go on M0
- [ ] Worker and D1: take down at M0, or dark for a week first
- [ ] Separate tailnet or ACL (M2); the identity check ships either way
- [ ] Phone as a page over Serve (recommended) or native iOS (M2)

Supersedes the map in #16 for everything after milestone 3. #17 and #18 close as superseded when M1 lands.

<details><summary>Proof</summary>

Full plan with evidence from six recon lanes: `_meta/plans/2026-08-26-office-mac-roadmap.md` (private vault). Earlier proposal folded in: `_meta/proposals/grok-bot-clone-macos-app.md`. Pipeline parked in `.agents/pipeline.json` at 92856d8 so no lane builds these before a milestone is opened.
</details>
