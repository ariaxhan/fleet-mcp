# Bounded brief surface expansion

- Trigger: dispatching nexus-office#618 with `_meta/services` included a TTS virtualenv; prompt rendering exceeded 1.8 MB.
- Generator v3 prunes `.venv`, `venv`, `node_modules`, `__pycache__`, `.git`, `dist`, and `build` at every directory depth, for directory and glob roots. Excluded roots refuse as unmatched; ordinary file and creation-target roots remain supported.
- Derived scope: maximum 500 unique paths and 32 KiB of UTF-8 path text, counting two separator bytes per path. Exceeding either limit refuses with rc 2 before writing output; narrow the roots. Overlapping roots count each path once.
- `derived_from.surface_excludes` and `derived_from.surface_limits` record the policy under the generator hash.
- Validation: all 27 `tests/test_brief_record.py` tests pass, including CLI generation over dependency trees, bounded rendering, path-count/byte refusals with no output file, and overlapping roots at the path limit.
- Full `npm test` stopped in `tests/crash_tower/test_crash_v0.py`: only 18 faults injected against a minimum of 30. Later suites were not reached.
