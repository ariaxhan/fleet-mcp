Origin: Aria directive 2026-11-02: "make it structurally impossible for these disconnection issues to happen. not another retry. not a temporary patch." Owned outcomes #772 (proxy/tunnel class) and #773 (machine-side outage) both closed 2026-11-03; no movement here since 2026-11-04. Class 1 was whole-proxy lapses on the VM-to-Mac CONNECT route; the proposed structural fix was flipping direction (Studio-initiated pull executor). Money for any purchase stays flagged to Aria, never bought.

## Acceptance
- [ ] A comment states, with evidence (commits, config, logs since 2026-11-03), whether the VM-to-Mac path still depends on the single egress proxy
- [ ] If it does: the Studio-initiated pull path (or equivalent removal of the proxy from the critical path) is built, landed, and a simulated proxy lapse does not stop work dispatch
- [ ] If it does not: the commit(s) that removed the dependency are linked and the issue is closed
- [ ] No retry-only or fallback-walk change counts as completion

SURFACE OF RECORD: comment on this issue with the evidence (no visible web surface).

