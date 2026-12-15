# Interrupt capture pre-implementation review

Tier 2. PROCEED: validate object/event/source/session ID before appending;
JSON encoding prevents session IDs from injecting extra log lines. Fail open
because this is observation, never a safety gate. No network/git/common.sh in
the handler. Reuse the existing ignored project runtime directory and startup
surface. Alternatives: AgentDB learning adds startup latency; a checkpoint
mutation risks corrupting authoritative resume state. Local JSONL is simplest.

Success: shared user|session binding, silent local capture, startup visibility,
truthful governance and I0.13 pointer. Synthetic tests cannot prove host event
delivery; live firing remains a separate acceptance item.
