🔧 ready to build

**One line:** Codex's exec sandbox cannot find `curl`, `python`, `pytest` or `exiftool`, so 14 of its 138 failed calls in 14 days were environment, not model.

- [ ] Check `shell_environment_policy` in `~/.codex/config.toml` and whether `~/.local/bin` and `/usr/bin` are on the sandbox PATH
- [ ] `python` is now shimmed to python3 in `~/.local/bin` by `_meta/services/install-agent-compat.sh`; confirm Codex sees it

<details><summary>Evidence</summary>

`not found: curl` from a zsh exec_command while `/usr/bin/curl` exists. Scanner and extracts: `_meta/research/tool-syntax-failure-taxonomy-2026-08-26/codex.py`.
</details>
