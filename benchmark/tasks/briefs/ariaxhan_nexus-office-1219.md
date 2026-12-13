Audition for the workhorse coder roster position, per the roster rules (tradition/roster.md): a challenger takes a position only by beating the incumbent on real work at maximum harness help.

## REOPEN — serving-gate kill overturned (Aria, Nov 22 21:30 PT)

Her words, verbatim: "dont kill a trial because u couldnt pull the model. pull it properly and run the proper benchmarks. why no retry??"

The serving-gate kill (commit 323ac9c: official `ollama pull inkling-2-mini` failed HTTP 412, "requires a newer version of Ollama" than installed 0.40.16) is OVERTURNED. The HTTP 412 is an Ollama-version gate, not a model defect. A pull failure is not a trial failure: pull it properly and run the proper benchmarks. The no-retry kill rule in the original brief does not stand and is struck below. The kill report at tradition/auditions/coder-inkling-2-mini/report.md stands as the record of the first attempt; this run replaces it with the full trial report and supersedes the roster's kill row with the real verdict.

Challenger: Thinking Machines Inkling 2 Mini (released 2026-11-20) - 26.4B total / 5.4B active, looped MoE, 1M context, text and image in. Apache 2.0. Build: Ollama tag `inkling-2-mini`, 20 GB. Other builds: MLX 4-bit 17.33 GB, GGUF UD-Q4_K_M 16.61 GB. Vendor claims (unreplicated; a reason to audition, not evidence): SWE-Bench Verified 79.2 vs 77.8, DeepSWE 48.2 vs 42.2, MCP Atlas 82.7 vs 77.3, ScreenSpot Pro 76.5/87.7 vs 57.6/78.9, OmniDocBench 92.8 vs 91.5, LongBench v2 66.9 vs 52.3. It concedes Terminal-Bench 2.1 (71.6 vs 73.0) and AutomationBench-AA.

Incumbent: Qwen3.8-27B, served by Ollama as tag `qwen3.8:27b` (on disk in ~/.ollama/models). Verify this is the production seating - the live `tradition implement` dispatches use it. #1185 found the global `tradition implement` default is mlx-community/Qwen3-Coder-30B-A3B-Instruct-4bit, not the Ollama incumbent; verify the actual incumbent seating before grading any rep.

## Security screening + sandboxing (gate first, Aria's standing condition)

Aria authorized trying new models only after proper security screening + sandboxing (muse-asks #48). Screen before seating, trial only inside the sandbox:

- License: verify Apache 2.0 against the Thinking Machines release page.
- Provenance: pull only the official Ollama registry tag `inkling-2-mini` (or the official Thinking Machines release). Verify the 20 GB size + digest after the pull before seating. No unofficial mirrors, no community repacks.
- Sandboxing: the challenger runs detached in its own copied trees (shadow execution), never on the primary path, so the primary is never delayed. No network access beyond the pull; no credential or environment access beyond what the harness already grants the incumbent.
- A pull or serving failure is a defect to fix, not a kill: upgrade, retry, and record what was fixed. A kill follows only a graded comparison (see Kill criteria under Method). Do not grade on a broken or unscreened serving path — fix the path, then grade.

## Method (Aria, 2026-10-28: real briefs, NOT the retired curated set)

Follow the DaisyRose #1185 run as the template: tradition/auditions/coder-daisyrose-27b/ (run_pairs.py over the current implement() pipeline, preflight.json, report.md). Seat the challenger in Tradition on REAL briefs from the live queue for the position's work class, through the normal pipeline at maximum harness help - same briefs, same gates, same completion verification as any lane. ARMATURE allocates the reps (Thompson Sampling over model x seat arms); rewards from verified outcomes only (done-verified vs escalated/failed), tokens and wall time as secondary axes. Grade on verified completions + wall-clock, with loop compute counted (the 5.4B-active looped MoE executes multiple passes; wall-clock as measured is the grade). Do NOT run tradition/auditions/coder/audition.py. It is retired (its docstring says so); the #520 verdict stands as history only.

Blocks - cover all four with real briefs: (1) the fleet patch battery at workhorse size; (2) terminal/agent tasks (Terminal-Bench-shaped: investigate a codebase, fix, test) - this is where the conceded Terminal-Bench gap gets tested; (3) a long-context retrieval block inside 1M; (4) tool-use blocks checking reasoning/tool-call fidelity through the Ollama build. The coder seat grades text work; image input is out of scope for this seat.

Grade on verified completions + wall-clock (tokens/turns secondary). Prove: >= incumbent verified completions. Kill: verified completions below incumbent on the patch battery, the long-context block degrades, serving mangles tool calls, or loop compute leaves the workhorse wall-clock class. Freshness: Inkling is the fresher challenger, so a tie goes to Inkling unless the incumbent's results clearly defend the jersey.

Prerequisite - serving: both models serve through Ollama, so the audition needs Ollama answering AND new enough to serve inkling-2-mini. Installed Ollama is 0.40.16, which refuses the pull (HTTP 412). Upgrade Ollama past 0.40.16 via the installed channel to a version that serves inkling-2-mini; record the pre- and post-upgrade versions. After the upgrade, verify the incumbent still serves before seating the challenger: /api/tags lists qwen3.8:27b and a smoke inference answers. Only then pull `inkling-2-mini` (official tag), verify the 20 GB size + digest, and seat it. If Ollama does not answer when you start: do the server-independent prep first, then finish with outcome='blocker' and a summary naming the wait - the runner holds the task. Do not spin waiting. Disk: verify free space before pulling (20 GB model).

Completion surface: report at tradition/auditions/coder-inkling-2-mini/report.md (head-to-head verified completions + wall-clock per block, both models on the same briefs, failure modes, per-run receipts) + the verdict recorded on tradition/roster.md (audition log row; the workhorse row updated if Inkling takes the position) with provenance: which briefs, what outcomes, links to the completion records. The verdict comes back to Aria.

Approved by Aria 2026-11-22 19:06 PT (Owner decision on muse-asks #48). Her words, verbatim: "Owner decision: Run the audition. Inkling 2 Mini gets pulled and trialled against Qwen3.8-27B at max harness; the verdict comes back to you.; approved + you are authorized to try all new models after proper security screening + sandboxing. do not ask every time". Standing authorization: try all new models after proper security screening + sandboxing, without asking each time. Reopened by Aria Nov 22 21:30 PT (main chat): the serving-gate kill is overturned; a pull failure is not a trial failure. Owner: Nexus / Tradition. Tier 2. Sequence: filed after SenseNova #1194 completed; DaisyRose #1185 retained Qwen3.8.

Evidence: muse-asks #48; release https://thinkingmachines.ai/news/inkling-2-mini/; DaisyRose report tradition/auditions/coder-daisyrose-27b/report.md (nexus-office #1185, closed); SenseNova audition nexus-office #1194 (closed); first attempt: serving-gate kill report tradition/auditions/coder-inkling-2-mini/report.md (commit 323ac9c), superseded by this run; roster method at tradition/roster.md; prior audition nexus-office #520 (format only; its curated-set method is retired).

## Acceptance
- [ ] Ollama upgraded past 0.40.16 with Qwen3.8:27b verified still serving; `inkling-2-mini` pulled from the official tag with 20 GB size + digest verified
- [ ] Security screening passed and recorded (Apache 2.0 verified, official Ollama tag only, 20 GB size verified); challenger sandboxed (detached shadow trees, no primary delay)
- [ ] Inkling 2 Mini seated in Tradition via Ollama (`inkling-2-mini` 20 GB) and answering; incumbent seating verified before grading
- [ ] Armature/shadow reps run on real briefs covering all four blocks (patch battery, terminal/agent, 1M long-context, tool-use) vs the incumbent on the same briefs
- [ ] Report at tradition/auditions/coder-inkling-2-mini/report.md with head-to-head verified completions + wall-clock per block, failure modes, and per-run receipts
- [ ] Verdict recorded on tradition/roster.md with provenance (briefs, outcomes, completion-record links), and reported back to Aria

