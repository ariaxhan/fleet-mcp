# Interrupt pre-implementation review
Tier 2. Verdict: PROCEED.

Goal: record validated user/session stop metadata locally and surface it at SessionStart.
Alternatives: AgentDB learn adds initialization/locking work; checkpoint mutation couples to
manifest schemas. Choose JSONL under the already ignored _meta/logs directory.
Input validation: require Interrupt, a bounded printable session ID, an allowed source,
and an absolute project directory. Serialize with jq, never evaluate payload text.
Edge cases: malformed/empty input, missing jq, system source and unwritable storage silently skip.
Architecture: share capture script's read mode with SessionStart; update adapter generator too.
Tests: registered command, both source spellings, validation, concurrent append, recall and failure paths.
Limits: source identifies a category, not a person's identity or an anchor-drift diagnosis.
Live host firing must be distinguished from synthetic script coverage.
