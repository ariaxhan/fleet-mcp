# Ask: office-serve emits a failure signal the moment a reply fails (event trigger, follow-up to #1201)

## Why

#1201 records HOW a worker died, but detection still polls: the ask-watch hook checks the state file every 10 minutes. Aria's order (Nov 21 15:56 PT): detection must be event based. On any ask failure, the server itself emits a signal so detection is instant with zero polling. The hook stays as backstop.

## Design (decided)

Trigger file plus watcher, with the emission as a hook in the failure path next to the #1201 death note.

### Emission: `_signal_failure()` in `client/office_ask.py`

A helper that, for a failed reply: records the reason on the message (the `death` field, when not already set), appends one JSON record to `ask-failures.jsonl`, and writes `ask-failure.trigger` (latest failure). Both files live next to `office-ask.json`, with paths derived from the state file location so tests can use a temp dir. The helper never raises: a signal failure must not break the failure path itself.

Call it at all three places a reply can end failed:

- `recover()` fail branch (line ~190): reason is the death note.
- `_answer_turn` exception path (line ~249, `Office could not answer:`): reason is the exception summary.
- `_answer_turn` empty-answer path (line ~269, `status='completed' if ok else 'failed'`): reason is that the backend returned nothing usable, plus the account. This is the path that failed reply 1000000107 on Nov 19 with empty text and no reason recorded anywhere.

### Consumer: LaunchAgent `com.nexus.ask-failure-watch`

A launchd agent with WatchPaths on the trigger file. On change it runs a repo script that:

- Reads the trigger record.
- Dedups via a filed-ids state file under a lock (launchd can fire more than once per write).
- Checks GitHub for an existing open issue whose title contains `ask-worker-<full numeric reply id>`, and files one only if none exists (the ask-watch hook's wake agent uses the same key and may file for the same failure; never double-file).
- Files with title `[watchdog-fix:ask-worker-<full numeric reply id>] Ask failure: <one line>` and a body carrying reply id, conversation, account, reason, timestamp, plus an `## Acceptance` section with unchecked checkboxes so runner intake picks it up (issues without Acceptance are silently dropped).
- Writes a notice to the muse-inbox in the same format as the existing inbox messages.
- The plist sets PATH explicitly so `gh` is found (launchd has a minimal PATH). Rate guard: one issue per reply id ever; the script exits quietly on duplicates.

## Acceptance

- [ ] A reply failed by `recover()` (resumes exhausted) leaves a `death` note, a record in `ask-failures.jsonl`, and a fresh `ask-failure.trigger`
- [ ] A reply failed by the `_answer_turn` exception path and one failed by the empty-answer path each leave the same three artifacts, with a reason that names the path
- [ ] `_signal_failure()` never raises when the state dir is unwritable
- [ ] The watcher files exactly one `[watchdog-fix:ask-worker-<reply id>]` issue per reply id, and files nothing when an issue for that reply id already exists
- [ ] `npm test` and `npm run shot` pass
- [ ] Verified live: a probe ask forced to fail (worker killed until resumes exhaust) produces the trigger files and a filed issue within seconds, and the hook backstop sees the same failure on its next poll without double-filing

Owner: Nexus Office chat.
Completion surface: the trigger files on the Studio, the filed `[watchdog-fix:ask-worker-<reply id>]` issue, and the live forced-failure test.

