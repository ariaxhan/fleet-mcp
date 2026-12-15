# Interrupt capture pre-implementation review

Tier 2. PROCEED: validate one JSON object, bound session ID, accept only user/session,
serialize compact JSON (no raw terminal text), append locally, surface on SessionStart.
No network/git/AgentDB in capture. Missing jq and malformed input are silent success.
Alternatives: AgentDB learn adds startup dependencies; checkpoint mutation risks
clobbering resume state. Local JSONL plus explicit reader is the smallest safe path.
Tests: capture-to-reader, excluded sources, malformed/multiple input, missing jq.
Live runtime firing is a separate acceptance gate and must not be inferred from tests.
