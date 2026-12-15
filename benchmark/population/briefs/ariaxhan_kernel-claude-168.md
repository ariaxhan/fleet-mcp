The v7 build skill carried an explicit interview pattern (v7.17.0 skills/build/SKILL.md:29): "I want to build [X]. Interview me using AskUserQuestion. Ask about implementation, UI/UX, edge cases, tradeoffs. Write spec to _meta/plans/." Lost in the v8 prose rewrite (b61ff76); HEAD keeps only a vague echo.

Scope:
- Restore and sharpen the recipe in skills/build; wire it into ingest (commission co-writing) and landing-page.
- Bake in the boundary rule: interviews are for bounded choices; open-ended strategy stays prose, never polls.
- Interview output feeds the commission (see companion issue).

Part of the 9.2 "loop at the boundary" release. Rationale: docs/positioning-fences-not-leashes.md.