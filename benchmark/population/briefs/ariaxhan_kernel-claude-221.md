🔧 ready to build

`skills/tearitapart/SKILL.md` has a `<skill_load>` block that loads `skills/quality`, `skills/testing` and `skills/security`. None of those directories exist in the repo, so the skill is broken inside the plugin, not only standalone.

| Consequence | |
|---|---|
| User-facing | `/kernel:tearitapart` runs without the three method blocks it claims to apply |
| Fix shape | either restore the three skills or drop the loads and inline what matters |

- [ ] Decide: restore or inline
- [ ] Add a test that every `<skill_load>` target exists (the version-sync test is the pattern)

<details><summary>Evidence</summary>

Found 2026-08-26 while choosing a kernel skill to ship standalone to ComposioHQ/awesome-claude-skills; `debug` was chosen instead because it has no such dependency.
</details>