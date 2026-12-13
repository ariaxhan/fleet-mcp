Source: Cloudflare changelog 2026-11-17 (Cloudflare CLI `cf` 1.0.0-rc.1, in beta since late September, recommended for trying on own projects before 1.0).

https://developers.cloudflare.com/changelog/post/2026-11-17-release-candidate/

Predecessor #380 (trial: cf CLI + cf docs search for Studio coding lanes, staging install) was retired unrun on 2026-10-21 with Aria's verdict that re-filing is free. This re-files it against the 1.0 release candidate, which is a materially new version (beta.16 -> 1.0-rc.1).

Trial (one Studio lane, staging install): install cf@1.0.0-rc.1 in an isolated lane environment, run `cf docs search` for 3 real tasks (D1, Queue, Tunnel) and one read-only API call (zones list), compare against wrangler/dashboard lookup time.

Proves: whether lanes can resolve Cloudflare docs/API questions in-terminal without browser/dashboard trips. Wrangler remains the deploy path; this trial does not change it.

Owner: Nexus Office.

## Acceptance

- [x] Timing comparison posted on this issue, with a recommendation to adopt or drop.

## Trial result — 2026-11-20

Recommendation: **adopt opt-in, pinned cf docs/API lookup; retain Wrangler for deploys and known command flags.** Isolated install `/tmp/nexus-cf-1193`, verified cf `1.0.0-rc.1`; existing Wrangler `4.151.0`. No production mutations or global install.

| Task | cf docs search | Search + selected page fetch | Wrangler help |
| --- | ---: | ---: | ---: |
| D1 remote migrations | 2.534 s | 2.641 s | 0.385 s |
| Queue retry delay / DLQ | 2.968 s | 3.095 s | 0.365 s |
| Existing Tunnel service guide | 2.396 s | 2.545 s | 1.114 s, service-install answer absent |

Read-only `cf zones list --per-page 5`: **0.431 s**, exit 0, 5 zones returned, 15 total (first page only). No zone names, IDs, or credentials published.

All three searches returned useful JSON results; selected full pages fetched and read with curl. Initial urllib fetch returned 403. Tunnel answer required result 2 and located a service guide rather than verifying service installation. Single sequential samples, command startup included; no human reading time. Wrangler D1/Queue commands were known in advance. These are feasibility measurements, not evidence cf is faster. Dashboard timing unavailable because the browser connector failed; comparison is against Wrangler only.

[Full trial report, queries, commands, limitations, and verification](https://github.com/ariaxhan/nexus-office/blob/1785519684b928b9d203a60d99a45e8446f7764a/docs/cf-cli-trial.md). [Landed commit](https://github.com/ariaxhan/nexus-office/commit/1785519684b928b9d203a60d99a45e8446f7764a).

Verification: requested unittest discovery and `npm test`, both **84 tests, OK**. Documentation only; no runner/app change or deployment. Issue left open for runner verification.

