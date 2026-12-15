Anti-erosion fence, from the trajectory runtime's migration-map pattern and the v7-v9 archaeology.

Evidence: kernel's GitHub layer, the spec-interview recipe, and matra's issues layer all died by EROSION during rewrites - zero removal decisions recorded. The archaeology's summary line: "features died by erosion, not decisions."

Scope:
- A mechanism (hook, skill section, integration, guard) may only be retired with a verdict record: what it was, why retired, what replaces it (or explicitly nothing), evidence.
- Rewrite PRs that orphan callers must surface it: a CI check greps for functions/sections losing their last caller in a diff and requires either a verdict record or a fix.
- Verdicts live small: one line in CHANGELOG "Removed" + a machine-readable entry; no new apparatus (scaffolding tripwire applies).

Part of the three-session 9.2 redesign (docs/execution-synthesis-2026-08-07.md).