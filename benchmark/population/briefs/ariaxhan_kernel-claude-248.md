🔧 ready to build

The 9.10.0 simplification deleted hook scripts and AgentDB machinery but left 148 tests that require those removed files.

**Why:** KERNEL cannot produce a truthful green release after deleting the implementation.

- Delete only tests whose required implementation was intentionally removed in 9.10.0
- Preserve tests for the four retained hooks and current AgentDB/runtime contracts
- `bash tests/run-tests.sh` passes
- Do not restore deleted machinery

Depends on: merged #246 and #247.