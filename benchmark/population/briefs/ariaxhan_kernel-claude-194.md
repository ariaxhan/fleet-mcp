## The gap

`tests/kernel9/test_adapters.py` checks that every Claude hook binding points at a script that exists on disk:

```python
class ClaudeAdapter:
    def test_hook_bindings_reference_real_scripts(self):
        ...
        rel = cmd.split("${CLAUDE_PLUGIN_ROOT}/")[1].split()[0]
        self.assertTrue(os.path.isfile(os.path.join(REPO, rel)), ...)
```

`CodexAdapter` has no equivalent. Its full method list:

```
test_native_manifest_exists_and_parses
test_native_manifest_declares_skills_explicitly
test_native_manifest_carries_the_interface_block
test_marketplace_uses_the_codex_shape
test_policy_authentication_uses_only_valid_variants
test_hooks_live_at_the_repo_root
test_hook_bindings_use_a_root_var_codex_actually_substitutes
test_normal_requests_reach_the_adaptive_router
```

Nothing resolves a Codex binding to a real path.

## Why it matters

This asymmetry is the second reason #191 shipped. That bug was a bad plugin-root variable, so every Codex command resolved to a nonexistent path, and the one test that could have caught it structurally did not exist for this host. The variable test caught nothing because it asserted our own invented constant; the path test that would have caught it was Claude-only.

Two hosts, one canonical generator, and only one of them gets its output resolved against the filesystem. Any future binding typo on the Codex side lands silently.

## Fix

Hoist the script-existence check into a host-parameterized test that runs for every host in `governance/hosts.json`, so adding a third host cannot quietly opt out of it. Splitting the command on a hardcoded `${CLAUDE_PLUGIN_ROOT}/` is part of what made it non-portable; strip whatever `${...}` prefix the binding carries instead.