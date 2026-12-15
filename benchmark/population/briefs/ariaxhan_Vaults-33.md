❓ **Needs a decision**

**In one line:** the goal is that a captured thought, an email, or a meeting can all start real work the same way, and right now only one repo's own feedback can.

| | |
|---|---|
| Sources that can start work | 1 (Matra's own feedback) |
| Sources captured but inert | meetings, phone captures, both mailboxes |
| Repos that can be worked | 1 of 68 |

```mermaid
flowchart LR
    subgraph "any source"
      A["meeting"] --> T
      B["capture"] --> T
      C["email"] --> T
      D["app feedback"] --> T
    end
    T["one issue,<br/>in the right repo"] --> W["one runner<br/>works it"]
    W --> P["a PR, or an<br/>honest refusal"]
```

The parts exist separately. This issue is the umbrella that says they are one system, and tracks the order they connect in.

**The pieces, and what each depends on**

| piece | needs first |
|---|---|
| find every repo | nothing |
| per-repo mechanics with defaults | find every repo |
| meetings become issues | routing, which needs repo discovery |
| email and captures become issues | the same routing |
| both GitHub identities | per-repo mechanics |

**What I need**
- [ ] Confirm the order, or say which piece you want first regardless
- [ ] How aggressive triage should be: does everything become an issue, or only things that look like work

**CHECK:** something captured on your phone, with no manual step, ends as an issue in a sensible repo, and the runner either opens a PR for it or explains on the issue why it did not.

<details><summary>What is already built</summary>

The execution half exists and runs hourly: it reads a repo's config, picks the next ready issue, runs Claude or Codex under a time cap, and opens a PR or parks the issue with a reason.

What is missing is everything upstream of it. The queue currently only ever fills from one app's feedback, so the runner is nearly always idle.

Four rules are already load-bearing in that runner and should hold for anything new: no-duplicates uses a hidden marker rather than a search; every stage runs even when an earlier one fails, and a partial run writes no heartbeat; every agent lane is time-capped; the issue is the only place anything reports.
</details>

<!-- seed:08-universal-trigger -->