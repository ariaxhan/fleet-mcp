Audition the SenseNova-Loop-9B FINAL weights for a specialist roster slot: agentic / data / cowork. Do NOT audition the preview. Owner decision: muse-asks #21, Aria Nov 19 17:13 PT. Sequence: filed after DaisyRose (#1185) completed; DaisyRose retained Qwen3.8, and its run is the method template for this audition.

## Challenger + build

- Model: SenseNova-Loop-9B final weights. Apache 2.0. Gated HF repo (request access, approval automatic). ~9B total / ~14.6B inference-equivalent, 32 physical layers / 56 executions, two-stream mHC, EN/ZH. Context 512K tokens (final; doubled from the preview's 262K).
- Seat the OFFICIAL GGUF Q5_K_M (6.67 GB) from sensenova/SenseNova-Loop-9B-GGUF. Other official builds: Q4_K_M 5.82 GB, Q8_0 9.80 GB, BF16 18.42 GB, mmproj F16 0.92 GB. Official AWQ 4-bit 6.12 GB. Community MLX 4-bit (netprojects) 6.47 GB.
- SERVING GATE FIRST: build the pinned vendor fork OpenSenseNova/llama.cpp @ 24ea7bb78... (resolve the full pinned commit from the official GGUF card; do not guess it). No mainline llama.cpp, no Ollama tag: upstream llama.cpp, LM Studio and Ollama do not support the sensenova_loop architecture yet. MLX is an alternative ONLY if mlx-lm is proven to run the loop arch; the netprojects MLX conversion existing does not prove that.
- Prove the Mac build executes the loop + mHC faithfully on final weights BEFORE grading anything. If the fork build does not reproduce loop execution on final weights, that IS the kill: record the failure precisely, write the report, and finish. Do not grade on a broken serving path.
- Disk: verify free space before pulling (6.67 GB model + fork build). DaisyRose started with 235 GiB free.

## Position

Agentic / data / cowork SPECIALIST slot (a new roster row), NOT the workhorse coder jersey. Qwen3.8-27B retains workhorse (#1185). This audition decides whether SenseNova earns its own specialist seat.

## Method: real briefs, not sets (Aria, 2026-10-28)

Follow the DaisyRose #1185 run as the template: tradition/auditions/coder-daisyrose-27b/ (run_pairs.py over the current implement() pipeline, preflight.json, report.md). ARMATURE allocates reps (Thompson Sampling over model x seat arms); rewards from verified outcomes only. Same briefs, same gates, same completion verification as any lane. Do NOT run the retired tradition/auditions/coder/audition.py.

Note from #1185: the former shadow.py hook was deleted by harness 8f7c314; changing shadow.json alone cannot run an audition. Seat/provider injection landed in harness 2d20da5. The DaisyRose lane also had to repair serving (custom llama.cpp backend build); the fork build here is the same class of work, budget for it.

## Blocks (2026-11-17 spec, now executable)

1. Data/SQL block (the BIRD claim).
2. Cowork/automation block (WorkBuddy / TeamBench / AutomationBench claims).
3. Long-context retrieval block inside 512K.
4. Document-understanding block.
5. Terminal/agent sanity block (vendor claims the preview's Terminal-Bench gap is closed: 40.45 to 59.55).

Incumbents: Qwen3.5-9B (small/fast) and Qwen3.8-27B (workhorse). VERIFY the actual incumbent seatings before grading: #1185 found the global tradition implement default (mlx-community/Qwen3-Coder-30B-A3B-Instruct-4bit) differs from the claimed incumbent. Grade on verified completions + wall-clock.

## Grading

- Prove: clearly above the 9B incumbent on agentic/data blocks, and at/above the workhorse on the cowork claims.
- Kill: Mac builds do not reproduce loop execution on final weights; verified completions at/below the 9B incumbent; or wall-clock leaves the small-model class.

## Completion surface

Report at tradition/auditions/sensenova-loop-9b/report.md with per-run receipts, plus the verdict on tradition/roster.md (new specialist row) with provenance: which briefs, what outcomes, links to the completion records. DaisyRose remains installed; do not disturb it.

## Acceptance
- [ ] Pinned OpenSenseNova llama.cpp fork built on the Studio; loop + mHC execution proven on final weights, or the kill recorded precisely
- [ ] Official GGUF Q5_K_M seated via the fork build (or MLX 4-bit only with loop execution proven in mlx-lm)
- [ ] All five blocks run as real-brief reps vs Qwen3.5-9B and Qwen3.8-27B with verified seatings
- [ ] Report at tradition/auditions/sensenova-loop-9b/report.md with per-run receipts
- [ ] Verdict on tradition/roster.md (new specialist row) with provenance
