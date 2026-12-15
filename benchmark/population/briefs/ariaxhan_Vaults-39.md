⛔ **Blocked on you** — one decision, and a guard I would like to add first.

**In one line:** intake is built and files nothing, because no repo has declared it accepts intake, and the obvious way to fix that would disable the Vaults repo's own push URL.

## The state

Intake works. Over your real 49 meetings it extracts 195 items, declines 485 as non-actionable, and files **zero**, because every target repo fails the opt-in gate:

| reason | items |
|---|---|
| repo has no `.agents/pipeline.json` at all | 129 |
| repo declares `intake` but not `granola` | 57 |
| repo is parked | 9 |

`ariaxhan/Vaults`, the catch-all that #28 routes unmatched items to, is in the first row. It has no config.

## The trap

Adding `.agents/pipeline.json` to Vaults with the safe-looking `capability: issue_only` does this:

```
$ pipeline-config.py enforce <repo with issue_only>
disabled push URL (issue_only does not permit push_branch)
push URL after:  DISABLED_READ_ONLY_ACCESS
```

Verified on a throwaway repo, not on Vaults. `dispatch.sh` calls `enforce` on **every opted-in repo, every run**. So opting Vaults in would disable the push URL of the repo that hosts the pipeline, the commissions, the chronicles and this issue tracker. A self-inflicted outage on your own git, caused by a security mechanism doing exactly what it was designed to do.

```mermaid
flowchart TD
    A["opt Vaults in<br/>so intake can file"] --> B["dispatch runs<br/>enforce every run"]
    B --> C{"capability<br/>permits push?"}
    C -->|"issue_only: no"| D["disable Vaults'<br/>push URL"]
    D --> E["nobody can push<br/>the vault"]
    style D fill:#fee,stroke:#c00
    style E fill:#fee,stroke:#c00
```

**The root cause is a conflation:** one file declares both "the runner may act here" and "intake may file here". Those are different questions, and Vaults wants a yes to the second and a careful answer to the first.

## What I want to add regardless of your answer

- [ ] **`enforce` must refuse to disable push on the repo that hosts the pipeline itself.** A tool may not disable the push URL of the repo it lives in. One guard, obviously correct, and it makes every option below safe.

## Then pick one

| option | consequence |
|---|---|
| **A. Separate the two declarations** (recommended) | intake opt-in stops requiring full pipeline opt-in. Vaults accepts intake; the runner still does not act on it. Most correct, one more field. |
| **B. Vaults as `commit_and_pr`** | push URL stays healthy, intake works, and the runner may also commit and open PRs on the vault. Bigger grant than the question needs. |
| **C. Route the catch-all somewhere else** | a dedicated inbox repo takes unmatched items. Keeps Vaults out of it entirely, adds a repo to maintain. |

<details><summary>Everything else about intake is done and proven</summary>

Commits `14c2e5361` and `c88bb8d3e`. 32 tests, up from 15.

**The opt-in gate is proven real, not incidental.** In an isolated copy with the ownership check patched to `return True`, exactly how it behaves the day #30 lands, `would_file` is 0 across the entire run and `jessstrom/matra` appears 115 times, refused every time.

That repo is the ideal witness: it already declares `intake: ["testflight", "d1_board"]`. It opted into other sources and not this one, so the refusal is its own stated position rather than a guess about its owner.

- **No-watermark refusal**: `--file` with no watermark exits 2 and names the three flags that scope it.
- **Idempotency**: markers listed and regexed, never `--search`. Proven to hold even after the duplicate issues were CLOSED, because the listing is `--state all`.
- **429 handling**: retried with backoff, and recorded as `rate_limited`, never as `no_transcript`. The two counts print separately.
- **3 personal meetings excluded** by an operator id list. Granola folders were checked first and cannot do it: 3 folders cover 17 of 49 notes, none personal, and membership is not written to disk.

The lane also caught its own near-miss: its first watermark test ran a live `--file` pass over 49 meetings and only filed nothing because nothing was opted in. One config file away from a test that files real issues. Now fully stubbed with `GitHub.create` wired to raise.
</details>
