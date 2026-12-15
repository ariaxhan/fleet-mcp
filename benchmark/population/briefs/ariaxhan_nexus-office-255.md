Sources-of-truth unification (Aria 2026-10-14; completion test 15:08 PT: one writer per fact).

**The fact:** "which model answers in Ask" has TWO writers today:
- **The stored selection** — the door's ask store (`~/.local/state/nexus-office/office-ask.sqlite3` + the app-side selection), set when Aria picks a model.
- **The code default** — `DEFAULT_MODEL` in `client/office_ask.py` (currently `claude:sonnet`, set deliberately in the 2026-10-14 stage-1 fixes when the Codex seat was down). A model-less `POST /api/ask/send` overwrites the stored selection with the running code's default (observed behavior, recorded in the stage-1 record) — so a client that simply doesn't name a model silently rewrites the user's preference, and a door restart with different code changes the effective answerer without any user act.

Client-local state (the iOS app's baked address + its on-device caches, the desktop viewer's saved logins) is per-device by nature and claims no shared state — except the saved-login custody, which was already unified 2026-10-14: the Studio keychain (service `nexus-office-desktops`) is the one home, with forget-on-refusal proven.

**Named home:** the stored selection. The code default's only legitimate role is seeding an EMPTY store.

**Stated default (fix):** a model-less send uses the stored selection; the code default applies only when no selection exists; nothing except an explicit user pick (or an explicit admin set) ever overwrites the store. Verification: pick a non-default model in the app, restart the door, send model-less — the answer's model is the picked one, and the store read-back agrees. Execution belongs to the next door landing train (canonical repo change + deploy), not this inventory lane.
