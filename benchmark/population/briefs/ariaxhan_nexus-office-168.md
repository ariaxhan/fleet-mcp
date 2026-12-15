🔧 **Ready to build**

**In one line:** `plans list` prints id, name, schedule, quarantine only; disabled plans (e.g. `nexus-work`) look runnable.

- [ ] Output shows `enabled`/`disabled` per plan, plus `disabled_reason` when set
- [ ] Test covers one enabled and one disabled plan

<details><summary>Source</summary>

`nexus/cli.py:162-167`.
</details>

Provenance: Aria queue lane 2026-09-13; recap `_meta/reports/2026-09-13-recap.md`; tower plan `_meta/plans/2026-09-13-tower-architecture.md`.
