🔧 **Ready to build**

**In one line:** things you capture on your phone or receive by email land as files nobody reads, when they should become issues like everything else.

| | |
|---|---|
| Captured today | phone captures, both mailboxes, meeting notes |
| Turned into issues | none of it |
| Where it lands instead | markdown files in an inbox folder |

```mermaid
flowchart LR
    P["phone capture"] --> N["inbox/raw/*.md"]
    E1["ariaxhan mail"] --> N
    E2["blinkbuild mail"] --> N
    N --> X["read by nobody"]
```

Two mailboxes, deliberately separate identities. Both already authenticate: the blinkbuild refresh token is in the keychain, the personal one is a stored token. Neither feeds anything.

**What this needs to do**
- [ ] Phone captures become issues, routed the same way meeting notes are
- [ ] Both mailboxes are read as separate identities, each item tagged with which account it came from
- [ ] Triage before filing: not every capture is a task, and an inbox of noise is worse than no inbox
- [ ] The same no-duplicates rule as every other source

**Email stays read-only.** Your standing rule is that sending is never automated. Intake may create an issue and draft reply bullets on it; it never drafts or sends a message.

**CHECK:** a phone capture appears as an issue within the hour; an email from the blinkbuild mailbox produces an issue tagged to that account, and no draft or sent message exists anywhere.

<details><summary>What exists now</summary>

Phone captures land in `CollabVault/inbox/raw/` with frontmatter (`type`, `status: inbox`, `stage: seed`, `source: mobile-capture`).

Credentials verified present c4a8a8b: keychain `blinkbuild-google-oauth-refresh-token`, and `_meta/gmail_token.pickle` for the personal account.

Triage is the hard half, not the plumbing. A capture is often a thought, not a task, and filing thoughts as issues destroys the queue's meaning.
</details>

<!-- seed:04-intake-sources -->