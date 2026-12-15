🔧 **Ready to build**

**In one line:** the autocorrect hook still tells the model "macOS grep has no -P" after the shim made it work, so today the model rewrote a working script; three smaller noise bugs ride along.

| | |
|---|---|
| Who it hits | every Bash call on a shimmed Mac that mentions `grep -P`, even inside a quoted string |
| Seen | 13 stale R6 notes across two sessions today; one working script rewritten with awk |
| Effort | four small edits in two hook files plus tests, one patch release |

```mermaid
flowchart LR
  A[model writes grep -P] --> B[PreToolUse: R6 says grep has no -P]
  A --> C[shim runs grep -P through rg: works]
  B --> D[model believes the note]
  C --> D
  D --> E[rewrites working code, blames macOS]
```

**Four defects**

| # | What | Fix |
|---|---|---|
| 1 | R6 is static; it never checks whether `grep -P` works on this host | Probe once, like R7 does with `have()`: `echo a \| grep -P a` succeeds, say nothing |
| 2 | R2b treats `2>/dev/null` and `~/x` as file paths | Skip tokens matching `^[0-9]*[<>]`; `expanduser` before `os.path.join` |
| 3 | syntax-coach reads `not found: curl` out of quoted output text | Anchor the unanchored alternative to line start, or require nonzero exit |
| 4 | No rule for `PIPESTATUS` in the zsh tool shell, where it is empty | New rule: top-level `${PIPESTATUS[` becomes `${pipestatus[` (zsh only, never inside a heredoc) |

**What I need**
- [ ] Fix the four, add one test each, release as a patch
- [ ] Re-run the 12-sample guard battery from #222 so the fix does not reopen a false positive

<details><summary>Proof</summary>

**Defect 1.** [autocorrect-bash.py#L361](https://github.com/ariaxhan/kernel-claude/blob/d480981bc01b5b8d32620da5714ff6a214aac8e9/hooks/scripts/autocorrect-bash.py#L361) emits the note whenever the regex matches; nothing probes the host. `have()` at [L78](https://github.com/ariaxhan/kernel-claude/blob/d480981bc01b5b8d32620da5714ff6a214aac8e9/hooks/scripts/autocorrect-bash.py#L78) is the pattern R7 already uses.

The shim: `_meta/services/install-agent-compat.sh` in Vaults, installed 2026-08-26, reinstalled at SessionStart. On this host: `/bin/bash -c 'echo a | grep -P a'` prints `a`, and `grep` resolves to `~/.local/bin/grep`.

The relapse: session `e90cfb41`, 2026-08-27 12:01, wrote `scripts/complexity.sh` with `| grep -P '^[^\t]+\t[0-9]+...'`. Its own run printed four result rows, so the pipeline worked. R6 fired twice in that session. The model's next line: "Two bugs in my own script (macOS `grep -P`, and the exit code read the wrong pipeline slot). Fixing with awk."

The actual bugs in that script: `[ "${PIPESTATUS[3]}" -eq 0 ]` read `sort`'s slot (always 0) instead of `grep`'s; and the test line `echo "exit ${PIPESTATUS[0]}"` ran in the tool's zsh shell, printed `exit ` blank, and was blamed on the script.

**Defect 2.** [autocorrect-bash.py#L294](https://github.com/ariaxhan/kernel-claude/blob/d480981bc01b5b8d32620da5714ff6a214aac8e9/hooks/scripts/autocorrect-bash.py#L294) skips only `|`, `>`, `>>`; [L299](https://github.com/ariaxhan/kernel-claude/blob/d480981bc01b5b8d32620da5714ff6a214aac8e9/hooks/scripts/autocorrect-bash.py#L299) joins `cwd` with `~/...` before expanding. Observed note: "R2b `2>/dev/null` does not exist and neither does /Users/.../Vaults/2>/dev. Not rewritten. R2b `~/.claude/plugins/installed_plugins.json` does not exist and neither does .../Vaults/~/.claude/plugins."

**Defect 3.** [syntax-coach.py#L131](https://github.com/ariaxhan/kernel-claude/blob/d480981bc01b5b8d32620da5714ff6a214aac8e9/hooks/scripts/syntax-coach.py#L131): the first alternative `not found: ` is unanchored. Observed: printing a GitHub issue body containing "`not found: curl` from a zsh exec_command" produced "`curl` is not on PATH: curl is missing from this shell's PATH (sandbox?); try `/usr/bin/curl`."

**Defect 4.** The Bash tool shell is zsh (`grep is a shell function from ~/.claude/shell-snapshots/snapshot-zsh-...`). zsh exposes `pipestatus`, not `PIPESTATUS`. Deterministic, safe to rewrite at top level.

**CHECK**
```
printf '%s' '{"tool_name":"Bash","cwd":"/","tool_input":{"command":"grep -P x f"}}' | python3 hooks/scripts/autocorrect-bash.py   # no R6 note on a host where `echo a | grep -P a` succeeds
printf '%s' '{"tool_name":"Bash","cwd":"/","tool_input":{"command":"cat ~/.zshrc 2>/dev/null"}}' | python3 hooks/scripts/autocorrect-bash.py   # no R2b note
printf '%s' '{"tool_name":"Bash","cwd":"/","tool_input":{"command":"a | b; echo ${PIPESTATUS[0]}"}}' | python3 hooks/scripts/autocorrect-bash.py   # updatedInput contains pipestatus
bash tests/run-tests.sh
```

Background: Vaults `_meta/research/tool-syntax-failure-taxonomy-2026-08-26.md`, chronicle `2026-08-26-tool-syntax-prevention.md`, prior conversation `c6b97054`.
</details>
