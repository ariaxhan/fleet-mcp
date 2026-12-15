🔧 **Ready to build**

**In one line:** every repo needs somewhere to say what an agent may do there, and it has to be one place, not a setting scattered across scripts.

| | |
|---|---|
| Exists today | `.agents/pipeline.json`, per repo |
| Repos carrying one | 2 |
| Missing | a way to set defaults once instead of per repo |

```mermaid
flowchart TD
    D["vault defaults<br/>one file"] --> Mmerge
    R[".agents/pipeline.json<br/>in the repo"] --> M
    M --> E["what this repo may do"]
    E --> C["capability<br/>the security boundary"]
    E --> L["labels, engine, caps"]
```

Most repos will want the same thing. Typing the same six fields into forty files is how they drift.

**What this needs to do**
- [ ] A vault-level defaults file: engine, labels, caps, the safe default capability
- [ ] A repo's own file overrides only what it wants to change
- [ ] Presence of a repo file is still the opt-in, so defaults alone never activate a repo
- [ ] `validate` reports the merged result, not just the local file, so what you read is what runs

**CHECK:** a repo whose config contains only `{"version": 1, "capability": "draft_only"}` resolves to a full working config, and `pipeline-config.py show` prints where each value came from.

<details><summary>Current shape</summary>

`_meta/services/issue-pipeline/pipeline-config.py` at `c4a8a8b4a5b5df8337ace2c50a1eb022e1458658`. Capability is the security boundary and is covered by 30 seeded-breakage tests; that part should not change. What is missing is only the defaults layer.

Fields today: `control_repo`, `code_repo`, `allowed_actor`, `engine`, `capability`, `branch`, `labels`, `cap_minutes`, `max_issues_per_run`, `intake`, `bot_marker`.
</details>

<!-- seed:02-repo-mechanics -->