# Interrupt capture pre-implementation review

Tier 2. Verdict: PROCEED.

Goal: record user/session turn interruptions and surface them at SessionStart,
including when AgentDB is unavailable. No network, git, or blocking decisions.
Scope: hook generator/manifest, capture script, startup reader, governance template
and generated adapters, host catalog/report, regression tests, research note.

Alternatives: AgentDB learn adds initialization/CLI latency; a handoff-only file
would remain invisible at ordinary resume. Chosen: project-local JSONL plus startup
reader, following existing project-local test-status surfacing.

Big 5: validate event/source/session/cwd; ignore malformed, system and missing-jq
input; silent I/O degradation is intentional for this observation hook. Fixed
filename, JSON encoding, no session ID in paths, no executable payload fields.
No new dependency (jq is already used by hooks). Small bounded reader (last five).
Tests: both source names, user/session/system, malformed types, missing jq, failed
write, concurrent appends, nested project cwd, registered command through actual
SessionStart. Synthetic tests cannot prove host dispatch or matcher parity.
Live interrupt and subsequent resume remain explicit acceptance requirements.
