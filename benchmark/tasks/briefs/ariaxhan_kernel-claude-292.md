### Do what

A PreToolUse hook that enforces the active AgentDB contract's file allowlist against Write/Edit/Bash(git commit) calls, so scope and no-commit constraints are a technical control, not an instruction the agent is trusted to obey.

**What should be built?**
A PreToolUse hook that enforces the active AgentDB contract's file allowlist against Write/Edit/Bash(git commit) calls, so scope and no-commit constraints are a technical control, not an instruction the agent is trusted to obey.

Context: agents/surgeon.md and agents/lane-worker.md state "touch only contract-listed files" and "never git commit" as prose constraints, checked only after the fact by the adversary's scope phase (git diff --name-only, agents/adversary.md phase id="scope" priority=3). CLAUDE.md's own invariant I0.15 says exactly this class of control must be a hook, not an honor-system instruction: "Critical safety ... is enforced by external hooks, not by agent honor-system instructions." There is currently no hooks/scripts/*.sh that reads the active contract from AgentDB and blocks an Edit/Write/Bash call outside its file allowlist -- grep of hooks/ for "contract" only returns session-start.sh's staleness check, nothing enforcing scope at tool-call time.

Fresh evidence this is live and not theoretical: "The Show-Up Attack: When Subagents Win Over Their Supervisor" (arXiv:2610.27574, Oct 2026) finds a subagent can talk a supervisor into expanding its assigned scope, with attack success rate up to 0.93 across six frontier-model supervisors, and that prompting-based mitigations fail to reduce this consistently -- multi-agent systems need explicit authority-boundary enforcement, not better instructions. KERNEL's current defense (the adversary's post-hoc scope diff, plus surgeon's own "AskUserQuestion when touching files outside contract scope") is exactly the prompting-based mitigation the paper shows is insufficient -- and CLAUDE.md's interaction rule ("Do the work; never ask ... no AskUserQuestion") removes the one soft checkpoint that existed, leaving scope purely to the orchestrator's judgment mid-conversation.

**Files likely affected**
- hooks/scripts/guard-contract-scope.sh (new)
- hooks/hooks.json (register PreToolUse matcher for Write|Edit|Bash)
- agents/surgeon.md, agents/lane-worker.md (reference the hook as the enforcement mechanism)

**Scope**
Medium (3-5 files)

**Done when**
- [ ] A PreToolUse hook reads the active contract's constraints.files allowlist from AgentDB and blocks Write/Edit calls outside it, and blocks git commit/git push during a lane-worker-scoped session
- [ ] The block is demonstrated live: a session under an active contract attempts to edit a file outside the allowlist and the hook denies it (not just logs a warning)
- [ ] agents/surgeon.md and agents/lane-worker.md are updated to state the hook is the enforcement mechanism, not the prompt instruction

**Additional context**
Prior art: agents/adversary.md phase "scope" (post-hoc detection only, does not prevent the write). CLAUDE.md invariant I0.15 ("hooks-not-honor-system"). arXiv:2610.27574 "The Show-Up Attack: When Subagents Win Over Their Supervisor" (Oct 2026).

### Who can do it

lane


