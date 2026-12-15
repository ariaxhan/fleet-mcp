Measured on a live Vaults session (2026-08-14, transcript attachment sizes): the kernel session-start.sh hook injects ~10.5KB (~2.6k tokens) every session: KERNEL quick reference, agentdb context block, highest-hit failures, pending review, and the code map.

Context: a SessionStart verbosity audit found this is now the single largest hook payload in the vault (vault-owned hooks are down to ~5.5KB combined after today's pulse.py and agentdb-inject.py trims). Startup context is re-read via cache every turn, so on a 191-turn session this block alone is ~500k cache-read tokens.

Proposed trims, in payload order:
1. Code map (8 hub lines + graphify usage): replace with one line pointing at `graphify query`; the hubs are stale within a day anyway.
2. Highest-hit failures: cap at 3 (currently 5) and drop the ones already covered by injection rules (rules.jsonl already fires them contextually at PreToolUse time, which is strictly better placement).
3. Quick reference: the agentdb command block duplicates what `agentdb wtf` prints; two lines would do.
4. Keep: branch/uncommitted state, pending review, blocker detection. Those are per-session facts a session can't cheaply reconstruct.

Target: under 4KB. Fix in kernel-claude and release; do not patch plugin caches.

🤖 Generated with [Claude Code](https://claude.com/claude-code)