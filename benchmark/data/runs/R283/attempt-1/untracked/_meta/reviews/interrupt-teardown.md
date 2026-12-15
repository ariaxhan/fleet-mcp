# Interrupt pre-implementation review
Tier: 2. Verdict: PROCEED.

Choose project-local JSONL plus SessionStart replay over AgentDB writes (startup cost,
shared vault routing) or checkpoint mutation (schema/atomicity coupling).
Input validation: accept only Interrupt, user/session, bounded string session ID.
Errors: silent success for missing jq, invalid input, or unwritable storage.
Security: JSON-encode untrusted IDs; never interpolate into paths or shell commands.
Resume: show last five records without consuming them; interruption is evidence of
an external stop, not proof of anchor drift or an identity beyond the source enum.
Tests: configured command, invalid inputs, missing jq, concurrent appends, replay.
Host-fired verification remains separate from synthetic coverage.
