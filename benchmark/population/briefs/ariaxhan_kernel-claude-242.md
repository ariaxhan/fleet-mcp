🔧 ready to build

SessionStart emits a shell error in every disposable flight checkout without `_meta/`, even though the hook exits zero.

**Why:** Nexus flights start noisy and falsely look unhealthy.

- Reproduce from a temporary git repo with no `_meta/`
- Keep session identity durable without writing into the target checkout
- Hook stderr is empty and exit is zero
- Release and verify the installed Claude runtime

Observed repeatedly on 9.9.1 at `hooks/scripts/session-start.sh:31`; current main 9.10.1 retains the write.