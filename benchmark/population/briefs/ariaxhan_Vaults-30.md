🔧 **Ready to build**

**In one line:** you have two GitHub identities and the runner only ever acts as whichever one happens to be active.

| | |
|---|---|
| Identities | `ariaxhan` and `ariablinkbuild` |
| Both authenticated | yes |
| Runner picks one deliberately | no, it inherits whatever is active |

```mermaid
flowchart TD
    R["dispatch"] --> Qwhich account<br/>owns this repo?
    Q -->|"personal"| A["act as ariaxhan"]
    Q -->|"blinkbuild"| B["act as ariablinkbuild"]
    A & B --> W["comment, branch, PR"]
```

The silo boundary is a real rule here, not a preference: blinkbuild work is a separate identity on purpose, and a comment posted from the wrong account is visible to other people.

**What this needs to do**
- [ ] Each repo's config names which identity acts there
- [ ] The runner selects that identity explicitly for every GitHub call, never inheriting the active one
- [ ] Refuse to act rather than guess when a repo does not say
- [ ] The same for the git remote: blinkbuild repos push over their own SSH alias

**CHECK:** with `ariaxhan` active, a run against a blinkbuild repo still comments as `ariablinkbuild`, confirmed by reading the comment author on the issue.

<details><summary>Why guessing is not acceptable here</summary>

`CodingVault/blinkbuild/CLAUDE.md` sets this as a hard invariant (B0.1): commits in the silo are authored as the blinkbuild identity and pushed over the `github-blink` alias, never to `ariaxhan`.

There is a recorded case of exactly this drifting silently: Google connectors ended up bound per-service to different accounts (Drive on blinkbuild, Gmail and Calendar on personal) and nobody noticed, which is why that path is now guarded.

`gh auth status` currently shows both accounts logged in, with `ariaxhan` active. Every `gh` call the runner makes today therefore acts as `ariaxhan`.
</details>

<!-- seed:05-both-github-identities -->