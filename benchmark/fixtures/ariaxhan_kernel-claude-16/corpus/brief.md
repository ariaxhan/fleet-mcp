## What should be built?

KERNEL's flow is linear: READ → CLASSIFY → RESEARCH → SCOPE → DEFINE SUCCESS → EXECUTE → LEARN.

No conditional branching. No cycles. Every task goes through every step even when unnecessary.

### Approach
Add conditional edges:
- Familiar + tier 1 → skip research, go to scope
- Scope reveals unknowns → loop back to research
- Execution fails → branch to debug, then retry
- Adversary rejects → loop to surgeon with feedback

## Files likely affected

- CLAUDE.md (update flow section with conditional edges)
- commands/ingest.md (add branch logic)
- commands/auto.md (add retry/loop logic)

## Scope

Medium (3-5 files)

## Done when

- [ ] Flow supports skip-research for familiar + tier 1 tasks
- [ ] Flow supports loop-back from scope to research
- [ ] Flow supports retry from adversary rejection to surgeon
- [ ] Auto mode uses loops with max iteration limit
- [ ] Ingest mode asks human at branch points