# Add llm-bench, model-familiarity-engine, and kernel-claude to the office runner

## Problem
llm-bench, model-familiarity-engine, and kernel-claude are not runnable through the office runner (com.nexus.runner). They run as one-off Studio commands. They need to be registered as runner-managed engines so the runner can dispatch, schedule, and track them.

This unblocks two pieces of work already in flight: the agentdb memory experiment, which grades with llm-bench, and the model-familiarity provenance fix, which needs a fresh certified run.

## Work
1. Find how the runner registers and runs repo-based jobs (config, registry, entry points). Read the runner docs and config on the Studio first.
2. Register all three engines:
   - llm-bench, repo `ariaxhan/llm-bench`, checkout `~/VaultsInternal/CodingVault/llm-bench`
   - model-familiarity-engine, repo `ariaxhan/model-familiarity-engine`, checkout `~/VaultsInternal/CodingVault/model-familiarity-engine`
   - kernel-claude, repo `ariaxhan/kernel-claude`, checkout `~/VaultsInternal/CodingVault/kernel-claude`
   For each, record the entry command, the environment (venv, Python), how results are reported back, and any scheduling. For kernel-claude, this also means the runner intakes its issues (it is not in the intake list today), so add it to the runner intake as well as registering it as an engine.
3. Run a smoke run of each engine through the runner (a small, cheap invocation) and verify the runner reports the result.
4. Document the registration: where it lives, what it contains, and how to add another engine.

## Constraints
- Do not change or break existing runner jobs.
- Do not run a full benchmark as the smoke test. Keep the smoke run small and cheap.
- The model-familiarity engine is NOT CERTIFIED. Registering it does not certify it. Its scores stay uncertified until the provenance fix lands (see ariaxhan/model-familiarity-engine, provenance fix issue).

## Acceptance
- [ ] All three engines run through the runner (smoke run each, results reported back)
- [ ] kernel-claude is in the runner intake (its issues are pickable)
- [ ] Registration documented (where it lives, how to add another engine)
- [ ] No existing runner job broken

