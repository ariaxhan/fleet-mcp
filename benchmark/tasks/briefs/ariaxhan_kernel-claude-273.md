Owner: Nexus Office chat: Self-Improvement Loop, Research Scout, Maintenance.

## Goal
CI passes on main. Each failing workflow has an owner and a fix, and the next push is green.

## Approach
Implementation: replace the shared rejected workflow OAuth secret with the verified personal runner setup-token. Run the three trusted automation jobs through the provider's pinned event-neutral base action, with scoped main-push triggers and explicit task tools. Retain schedules, manual dispatch, merged-PR integration and all failure gates.

## Acceptance
- [ ] Each failing workflow (Self-Improvement Loop, Research Scout, Maintenance) has a named owner recorded on this issue.
- [ ] Each failure has a root cause and a fix landed on main.
- [ ] A push to main after the fixes shows all three workflows green.
- [ ] The fix does not weaken a gate or skip a check to get green; a skipped check is recorded as a separate issue.

<details>
<summary>Original requests and provenance</summary>

Source: Legacy public issue body: https://github.com/ariaxhan/kernel-claude/issues/273, read 2026-12-04. Relay of Aria, Dec 2 21:35 PT main chat; original native chat locator unavailable.

> Owner: Nexus Office chat.
> 
> In one line: Get main green. Three workflows are failing on main and unowned: Self-Improvement Loop, Research Scout, Maintenance.
> 
> Goal: CI passes on main. Each of the three failing workflows has an owner and a fix, and the next push is green.
> 
> Why: The retrospective mechanism is the showpiece, and it cannot be trusted while main is red. These three failures (#263, #264, #265) are unowned rot-watch reports. A red main undermines every KERNEL claim about verification.
> 
> Origin: Aria, Dec 2 21:35 PT, main chat: demo issues for kernel, modelmind, llm-bench, and model-familiarity-engine. Filed as waiting for Aria so she can press it during the Dec 3 Agoda demo.
> 
> ## Acceptance
> - [ ] Each failing workflow (Self-Improvement Loop, Research Scout, Maintenance) has a named owner recorded on this issue.
> - [ ] Each failure has a root cause and a fix landed on main.
> - [ ] A push to main after the fixes shows all three workflows green.
> - [ ] The fix does not weaken a gate or skip a check to get green; a skipped check is recorded as a separate issue.
> 

Text SHA256: `1fd2f88ad679aa2f3986c6e5c39d49931344dbd0236d3a52bfec1f63b92ed9f2`

</details>

<details>
<summary>Interpretation, artifacts and evidence</summary>

### Interpretation
Nexus Office chat owns each of the three workflows. The task executor owns repair and verification. Retain all existing tasks and gates; no issue closure or comments from this attempt.

### Artifacts
- https://github.com/ariaxhan/kernel-claude/blob/7c910da901aeb7fa7fe3539363ec3e20579e2329/docs/ci-workflows.md

### Evidence
- All three workflows shared the old CLAUDE_CODE_OAUTH_TOKEN (last updated 2026-03-23) and failed before model usage. The personal runner setup-token authenticated successfully; the repository secret was refreshed on 2026-12-05 UTC through stdin.
- Fix landed: https://github.com/ariaxhan/kernel-claude/commit/7c910da901aeb7fa7fe3539363ec3e20579e2329
- Local full gate: tests/run-tests.sh, 45 passed, 0 failed (temporary fixture signing disabled to match CI and repository settings). Generated governance current.
- Independent review approved; scanner severity gate and provider is_error:true failure checks retained. No check was skipped or suppressed to obtain green. Existing event-specific merged-PR and test-autofix conditions remain unchanged.
- Self-Improvement Loop: success, push at 7c910da901aeb7fa7fe3539363ec3e20579e2329; https://github.com/ariaxhan/kernel-claude/actions/runs/47462636803
- Research Scout: success, push at 7c910da901aeb7fa7fe3539363ec3e20579e2329; https://github.com/ariaxhan/kernel-claude/actions/runs/47462636654
- Maintenance: success, push at 7c910da901aeb7fa7fe3539363ec3e20579e2329; https://github.com/ariaxhan/kernel-claude/actions/runs/47462636794
- Tests &amp; Quality: success, push at 7c910da901aeb7fa7fe3539363ec3e20579e2329; https://github.com/ariaxhan/kernel-claude/actions/runs/47462636756
- HOL Plugin Scanner: success, push at 7c910da901aeb7fa7fe3539363ec3e20579e2329; https://github.com/ariaxhan/kernel-claude/actions/runs/47462636594

</details>

<details>
<summary>Canonical JSON (edit this through issue_record.py)</summary>

<!-- vaults.issue/v1 -->
```json
{
  "acceptance": [
    {
      "done": false,
      "text": "Each failing workflow (Self-Improvement Loop, Research Scout, Maintenance) has a named owner recorded on this issue."
    },
    {
      "done": false,
      "text": "Each failure has a root cause and a fix landed on main."
    },
    {
      "done": false,
      "text": "A push to main after the fixes shows all three workflows green."
    },
    {
      "done": false,
      "text": "The fix does not weaken a gate or skip a check to get green; a skipped check is recorded as a separate issue."
    }
  ],
  "approach": "Implementation: replace the shared rejected workflow OAuth secret with the verified personal runner setup-token. Run the three trusted automation jobs through the provider's pinned event-neutral base action, with scoped main-push triggers and explicit task tools. Retain schedules, manual dispatch, merged-PR integration and all failure gates.",
  "artifacts": [
    "https://github.com/ariaxhan/kernel-claude/blob/7c910da901aeb7fa7fe3539363ec3e20579e2329/docs/ci-workflows.md"
  ],
  "dependencies": [],
  "evidence": [
    "All three workflows shared the old CLAUDE_CODE_OAUTH_TOKEN (last updated 2026-03-23) and failed before model usage. The personal runner setup-token authenticated successfully; the repository secret was refreshed on 2026-12-05 UTC through stdin.",
    "Fix landed: https://github.com/ariaxhan/kernel-claude/commit/7c910da901aeb7fa7fe3539363ec3e20579e2329",
    "Local full gate: tests/run-tests.sh, 45 passed, 0 failed (temporary fixture signing disabled to match CI and repository settings). Generated governance current.",
    "Independent review approved; scanner severity gate and provider is_error:true failure checks retained. No check was skipped or suppressed to obtain green. Existing event-specific merged-PR and test-autofix conditions remain unchanged.",
    "Self-Improvement Loop: success, push at 7c910da901aeb7fa7fe3539363ec3e20579e2329; https://github.com/ariaxhan/kernel-claude/actions/runs/47462636803",
    "Research Scout: success, push at 7c910da901aeb7fa7fe3539363ec3e20579e2329; https://github.com/ariaxhan/kernel-claude/actions/runs/47462636654",
    "Maintenance: success, push at 7c910da901aeb7fa7fe3539363ec3e20579e2329; https://github.com/ariaxhan/kernel-claude/actions/runs/47462636794",
    "Tests & Quality: success, push at 7c910da901aeb7fa7fe3539363ec3e20579e2329; https://github.com/ariaxhan/kernel-claude/actions/runs/47462636756",
    "HOL Plugin Scanner: success, push at 7c910da901aeb7fa7fe3539363ec3e20579e2329; https://github.com/ariaxhan/kernel-claude/actions/runs/47462636594"
  ],
  "goal": "CI passes on main. Each failing workflow has an owner and a fix, and the next push is green.",
  "interpretation": "Nexus Office chat owns each of the three workflows. The task executor owns repair and verification. Retain all existing tasks and gates; no issue closure or comments from this attempt.",
  "owner": "Nexus Office chat: Self-Improvement Loop, Research Scout, Maintenance.",
  "requests": [
    {
      "source": "Legacy public issue body: https://github.com/ariaxhan/kernel-claude/issues/273, read 2026-12-04. Relay of Aria, Dec 2 21:35 PT main chat; original native chat locator unavailable.",
      "text": "Owner: Nexus Office chat.\n\nIn one line: Get main green. Three workflows are failing on main and unowned: Self-Improvement Loop, Research Scout, Maintenance.\n\nGoal: CI passes on main. Each of the three failing workflows has an owner and a fix, and the next push is green.\n\nWhy: The retrospective mechanism is the showpiece, and it cannot be trusted while main is red. These three failures (#263, #264, #265) are unowned rot-watch reports. A red main undermines every KERNEL claim about verification.\n\nOrigin: Aria, Dec 2 21:35 PT, main chat: demo issues for kernel, modelmind, llm-bench, and model-familiarity-engine. Filed as waiting for Aria so she can press it during the Dec 3 Agoda demo.\n\n## Acceptance\n- [ ] Each failing workflow (Self-Improvement Loop, Research Scout, Maintenance) has a named owner recorded on this issue.\n- [ ] Each failure has a root cause and a fix landed on main.\n- [ ] A push to main after the fixes shows all three workflows green.\n- [ ] The fix does not weaken a gate or skip a check to get green; a skipped check is recorded as a separate issue.\n"
    }
  ],
  "schema": "vaults.issue/v1",
  "title": "Fix CI on main: Self-Improvement Loop, Research Scout, and Maintenance workflows are failing"
}
```
<!-- /vaults.issue/v1 -->

</details>

