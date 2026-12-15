## What should be built?

KERNEL's workflow is embedded in CLAUDE.md XML. Hard to share, version, or compose.

Add standalone workflow definitions in a `workflows/` directory.

### Example format
```markdown
# workflows/feature-implementation.md
## Trigger
- issue_labeled: "feature"
- command: /kernel:feature
## Steps
1. Scout — Map affected areas
2. Researcher — Find anti-patterns
3. Surgeon — Implement
4. Adversary — Verify
5. Validator — Pre-commit checks
## On Failure
- Step 3 fails: Retry with narrower scope
- Step 4 fails: Return to step 3 with feedback
```

## Files likely affected

- workflows/ (new directory)
- CLAUDE.md (reference workflows/)
- commands/ingest.md (load workflow definition)

## Scope

Medium (3-5 files)

## Done when

- [ ] workflows/ directory with at least 3 definitions (feature, bugfix, refactor)
- [ ] Consistent markdown structure
- [ ] CLAUDE.md references workflows/
- [ ] Workflows loadable by commands