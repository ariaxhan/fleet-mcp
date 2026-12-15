👀 in review · on branch fix/guard-precision-and-autocorrect (9.5.2)

**One line:** a refusal carries the problem, never the fix; 91 of 98 wrong invocations that printed a usage banner returned exit 0, so the model never learned it had failed.

```mermaid
flowchart LR
    A[agent writes command] --> B{autocorrect-bash PreToolUse}
    B -- rewrite + one-line note --> C[guard-bash] --> D[runs corrected]
    D --> E{syntax-coach PostToolUse}
    E -- usage banner / illegal option / cd failed --> F[one line naming the correct form]
```

New hooks (all advisory class, never refuse): `autocorrect-bash.py`, `autocorrect-tool-input.py` (WebFetch prompt, Chrome tabIds/batch shape, Read offset), `syntax-coach.py`. Plus a conditional "This machine" card in session-start, and the delegation rule rewritten from "default is inline" (measured: spawns per call down 30% in a month, Workflow tool usage 13 to 0).

- [ ] Review the rewrite rules R1 to R8 for meaning preservation
- [ ] Decide whether the machine card should also ship to the Codex adapter

<details><summary>Evidence</summary>

`hookSpecificOutput.updatedInput` confirmed for built-in and MCP tools on Claude Code 2.1.246. Codex 0.147 parses but ignores updatedInput, so Codex gets environment fixes only.
</details>
