Parent: #92. Depends on: one repair issue per failed check. Consumer: #93.

Done:
- Probe output records the stable check ID, owner repository, repair issue number, and current pass or fail state.
- State is deterministic across identical reruns.
- #93 can identify the exact repair issue for a passing check without title or evidence-text matching.