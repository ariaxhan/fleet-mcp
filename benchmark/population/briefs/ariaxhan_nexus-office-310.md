Build commission — Aria's GO, 2026-10-15 19:55 PT: "Build the Cloudflare shadow." (Work Order 2's first step.)

BUILD:
1. Cloudflare primitives on Aria's account (the Attest account/pattern): a D1 database holding fault + dispatch records (the #300/#301 record shapes), a Queue feeding a dispatch consumer Worker, an R2 bucket for receipts. One Worker (or a small set) exposing: record ingest (authenticated), the dispatch consumer, and a parity readout endpoint. Infrastructure named distinctly as the shadow (e.g. nexus-shadow-*); it must never collide with Attest's live resources.
2. Dual-write: the producers that write the Studio record store (fault records from #300, dispatch records from #301, and the conversion producers as they land) ALSO write every record to the shadow at creation. The Studio store stays authoritative in every conflict. If a producer does not exist yet, wire the shadow hook as part of that producer's landing — the shadow infra + ingest lands now, hooks land with producers.
3. Read by NOBODY operationally: no UI work, no routing depends on it, no cutover, no migration. GitHub stays home of code, work orders, provenance.
4. Parity harness (the point of the exercise): the shadow consumer executes dispatch decisions and gate verdicts against shadow state ONLY (no real-world side effects — worker invocations are simulated/recorded, never fired). A comparator (scheduled Worker or jobrun job) continuously diffs: for the same input records, did both sides produce the same dispatch outcomes and the same gate verdicts? Parity evidence accumulates as data (per-record outcome pairs + a running parity summary) readable on demand.

CREDENTIAL ROUTE (known): Cloudflare deploys from the Studio use the API token in ~/.zshenv (zsh contexts auto-source it; bash/SSH do not — use a zsh invocation or the binding route, as the Attest builds did). Follow the escalation ladder before reporting any credential blocker: Muse's routes, then a Studio agent's, then — only then — name the exact blocker.

ACCEPTANCE = landed proof, reported as state not narrative:
- Shadow resources exist on the account (D1/Queue/R2/Worker named in a completion comment with their ids).
- A test record dual-written from a Studio producer appears in D1 byte-identical in shape; its receipt object exists in R2.
- The consumer processes a queued dispatch record and records a simulated outcome; the comparator reports the pair (Studio outcome vs shadow outcome) as MATCH for the test record.
- Parity window then runs continuously; the running parity summary is the completion surface for the graduation decision (Aria's, separate).
