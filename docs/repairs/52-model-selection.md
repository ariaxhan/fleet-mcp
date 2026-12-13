# Issue 52: model-selection dependency repair

Checked 2026-12-13 UTC. Scope: personal-project records only.

## Diagnosis

The supplied attempt evidence records the same #29 stop three times: waiting
on #33 for the exact benchmark model and CLI selection. Live Fleet issue_get
reads of #29 and #33 confirm that #33 itself requires #29's completed harness.
Waiting for the completed freeze to choose the implementation pair creates a
cycle. Selecting the pair before freeze does not authorize benchmark execution.

## Dispatched repair

Muse inbox request `20261213T001851Z_dec5a3` asks the Unified MCP Server owning
chat to record the exact model ID and CLI version before freeze, provide its
decision evidence, and have a person requeue #29. No issue was closed or edited.
No benchmark arm, freeze, deployment, or publication was performed.

SSH Muse completed successfully. Its goal file at
`/home/hatch/workspace/goals/fleet-mcp-unified-server/GOAL.md` identifies owning
chat `28a23458` and says Codex solo, most recent, without the exact pair.
The inbox request was written successfully through the documented runner CLI.
The first CLI write failed because this lane's HOME resolves to its checkout.
Use the supported explicit root for subsequent reads and writes:

```sh
MUSE_INBOX='/Users/slowember/Library/Application Support/muse-inbox' python3.12 -m runner muse list --for ariaxhan/fleet-mcp#52
```

Run that command from the nexus-office checkout. An initial list and search
without MUSE_INBOX inspected the wrong root; the corrected search covered all
inbox folders including archive and found no existing #52 selection request.

## Previous checkpoint (superseded by verification below)

This is dispatched, not fixed. Waits on ariaxhan/fleet-mcp#33 owning-chat
selection and a person to requeue #29. Read the reply, independently check the
recorded pair against the affected capture surface, then acknowledge the reply
with that evidence. Preserve all failed-attempt evidence. Do not treat a reply
or this note as token-capture confirmation. Do not run a with arm before
bench-prereg-v1.

The supplied previous attempt directory is absent in this lane, and this
checkout has no task checkpoint or handoff directory. No prior effects were
repeated. Local-model shadow is ineligible: this repair concerns an external
owning-chat decision and inbox delivery, with no isolated credential-free
failing acceptance test.

## Local checks

`npm test` passed after `npm ci --ignore-scripts` installed the missing local
`tsx` dependency. `git diff --check` passed. These checks validate the checkout,
not the unresolved owning-chat decision or the benchmark capture acceptance.


## Verified resolution, 2026-12-13 UTC

The previous attempt stopped after dispatching the repair and before consuming
Muse's reply. This attempt read its log and the repair checkpoint above, then
verified the completed effects without dispatching them again.

- Muse reply `20261213T002436Z_4e682b` records the pre-freeze implementation
  selection: `gpt-6.1-sol`, reasoning effort `low`, `codex-cli 0.163.0`.
- The selection is committed in `docs/prereg-status.md` at
  `cea2a0919e83d185fc7af868f0d286b5cd0a6a31`. GitHub's compare API confirms
  that main contains that commit (status `ahead`, `behind_by: 0`).
- Fresh Fleet `issue_get` reads independently confirm the selection on
  [#29](https://github.com/ariaxhan/fleet-mcp/issues/29#issuecomment-7663213174)
  and [#33](https://github.com/ariaxhan/fleet-mcp/issues/33#issuecomment-7663206705).
  SSH read of Muse's goal record confirms the same model and CLI pair.
- A scoped read-only query of the live runner ledger confirms task 742,
  `ariaxhan/fleet-mcp#29`, is `ready`, updated at Unix timestamp
  `1797121626.7632089`. Its note records the selection, cites Aria's Dec 12
  release instruction, and directs harness implementation with the pinned pair.
  The owner-directed requeue has therefore occurred. No ledger writes were
  performed by this attempt, and previous attempts remain preserved.
- Muse's reply was acknowledged with the independently observed issue, commit,
  goal, and queue evidence. The CLI returned `status: done` and an archival
  timestamp. No new request or duplicate implementation dispatch was needed.

The selection cycle and requeue acceptance for #52 are resolved. This does not
claim #29's token-capture acceptance: that implementation belongs to the now
ready #29. #33 remains unfrozen. No benchmark arm, freeze, deploy, or publication
was performed. The earlier checkpoint's absent-directory statement describes
that attempt only; this attempt could read the supplied prior log.

Local-model shadow remains ineligible: this is external state verification,
with no isolated credential-free failing acceptance test or implementation.

Current validation: `npm test` passed all 121 tests and the migration check
(source: `/tmp/fleet52-current-tests.log`, this attempt). The first invocation
failed because `tsx` was absent; `npm ci --ignore-scripts` completed successfully,
then the documented suite passed. `git diff --check` passed. These tests check
checkout health; the live records above establish the repair and requeue.
