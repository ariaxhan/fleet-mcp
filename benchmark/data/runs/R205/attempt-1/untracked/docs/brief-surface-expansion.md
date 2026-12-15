# Bounded brief surfaces — nexus-office#618

- Generator v3 prunes `.venv`, `venv`, `node_modules`, `__pycache__`, `.git`, `dist`, `build` path components for directory and glob roots; explicit excluded paths also refuse.
- `derived_from.surface_exclusions` records the policy; `claim_scope_limits` records the limits.
- Unique derived scope: at most 256 paths and 32 KiB of UTF-8 path text (including one separator byte per path). Limits bound both many short paths and fewer long paths. Overlap counts once.
- Overflow refuses with rc 2 and a request to narrow roots, before stamping/writing; no partial scope or output record. Roots with no eligible files refuse.
- Regression: `tests/test_brief_record.py` covers 2,100 excluded files, directory/recursive-glob expansion, recorded exclusions, render size, explicit exclusions, and CLI count/byte overflow with no output file.
- Validation: 26 brief-record tests pass. Full `npm test` stops in the unrelated crash-tower fault-injection test: 18 injected faults versus minimum 30. No app appearance changes.
