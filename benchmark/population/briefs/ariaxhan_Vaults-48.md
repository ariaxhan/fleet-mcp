🔧 ready to build

**One line:** 100 of 1235 errored tool calls in 14 days were Granola `get_meeting_transcript` rate limits from one sync job calling sequentially with no backoff.

- [ ] Add a per-call delay and retry-on-429 to the granola sync job
- [ ] Stop recording a rate-limited meeting as "no transcript" (known gotcha in agentdb)

<details><summary>Evidence</summary>

Errors all read `Rate limit exceeded. Please slow down requests.`; all from claude-opus-5 sessions of the sync job. Report: `_meta/research/tool-syntax-failure-taxonomy-2026-08-26.md`.
</details>
