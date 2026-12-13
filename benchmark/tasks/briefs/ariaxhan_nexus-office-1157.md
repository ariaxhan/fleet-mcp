## Context

Aria reported (Nov 17, in the app and to Muse) that every message in the Ask tab starts Claude fresh instead of resuming the ongoing conversation: each message shows "claude is starting", context is not maintained across messages, and every reply behaves like a fresh copy. Office build 8 was scoped to include "one ongoing conversation instead of a fresh copy each message", but the behavior persists: runs in `office-session-runs.json` still fork per message (latest run 2026-11-17 11:10, `fork: true`), and Aria asked that proper resumption be prioritized.

## Scope

Make the Ask tab resume the existing session for a conversation: each new message goes to the same Claude session (same session id), with full context preserved. A fresh session starts only when the user starts a new conversation.

## Acceptance

- [ ] Sending a follow-up message in an existing Ask conversation resumes the same Claude session (same session id across messages in one conversation; verified in the session/run records, not only from UI text)
- [ ] The agent answers follow-ups using earlier context from the same conversation (verified by a two-message probe: ask it to recall a fact from the first message)
- [ ] "Claude is starting" does not appear on follow-up messages in an ongoing conversation
- [ ] Starting a new conversation still starts a fresh session, with no context bleed between conversations
- [ ] Verified live in the app on the phone, not only in a test harness

