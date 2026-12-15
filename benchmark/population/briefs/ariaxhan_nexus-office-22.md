⛔ **Blocked on you** — the code is on `main` and tested. Two clicks left: enable Serve on the tailnet, then run `tailscale serve --bg 8790` yourself.

**In one line:** the same local door opens on the iPhone over Tailscale, so a gate can be answered from the sofa, and nobody else on the tailnet can open it.

| | |
|---|---|
| How | `tailscale serve` fronts port 8790 with HTTPS on the tailnet name; the server serves one plain HTML page for phones |
| Who gets in | requests carrying Aria's tailnet identity; everyone else 403. Tim's Mac mini is on this tailnet today |
| What is never served | the harness at 8787: its write endpoints have no auth |
| Usable when | a gate raised on the Mac is answered from the phone |
| Effort | about 3 agent hours plus one click from Aria |

```mermaid
flowchart LR
  P[iPhone Safari] -->|https tailnet name| T[tailscale serve]
  T -->|identity headers| S[office serve :8790]
  S -->|login is Aria| OK[page · gate · roster]
  S -->|anyone else| NO[403]
```

**Build**
- [ ] `office serve` answers `GET /` with a phone page: raised hand first, roster, issue buttons, gate answer. One file, no framework, no build step.
- [ ] Identity check on every request, allowlist of one login, proven with a curl that spoofs the header from loopback
- [ ] `tailscale serve --bg 8790`, run alone (it hung once inside a compound command)

**Check**
- [ ] from the phone: open the tailnet URL, answer a gate, watch the run continue on the Mac
- [ ] `curl` with a stranger login header gets 403; without the header on loopback still works for the Mac app

**Needs Aria**
- [ ] Enable Serve on the tailnet (one click in the admin console)
- [ ] Separate tailnet for this Mac, or an ACL on the current one; the header check stands either way
- [ ] Native iOS target instead of the page? Needs the paid developer account so it does not expire weekly

<details><summary>Proof</summary>

`tailscale serve status` on 2026-08-26: no config. Tailnet members: `tailscale status` lists `timothys-mac-mini`. Harness unauthenticated writes: `dashboard/server.py:239, 255` guard only two endpoints; `handlers.py:312` takes `allow_shell` from the request body. CLI path: `/Applications/Tailscale.app/Contents/MacOS/Tailscale`.
</details>
