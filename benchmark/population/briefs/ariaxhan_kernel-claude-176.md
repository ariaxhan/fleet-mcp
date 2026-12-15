Every kernel hook fails with exit 127 under Codex (v0.147.0, kernel 9.1.1 cache): hooks/hooks.json - the file BOTH hosts read - references CLAUDE_PLUGIN_ROOT, which Codex never sets, so every command resolves to /hooks/scripts/... and is not found.

Latent since at least v9.0.0 (verified: zero CODEX_PLUGIN_ROOT refs in v9.0.0:hooks/hooks.json); surfaced now that Codex runs hook events. The codex-flavored root hooks.json (CODEX_PLUGIN_ROOT vars) is read by NOTHING - no script writes or reads it; it is dead weight and a false sense of coverage (a fence that fails dark, #173 class).

Fix: make hooks/hooks.json host-agnostic - every command uses ${CLAUDE_PLUGIN_ROOT:-$CODEX_PLUGIN_ROOT} (shell-expanded at hook exec; verified both directions with env -i). Root hooks.json retirement gets a ledger verdict when #174 lands; until then it stays untouched.

Release as 9.1.2 so both host caches pick it up.