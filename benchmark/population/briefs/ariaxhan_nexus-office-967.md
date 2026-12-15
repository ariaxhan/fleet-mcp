Origin: Self-Correction Illusion, arXiv:2606.05976. Finding: relabeling a claim from its own thought to an external role (for example, "a colleague wrote this") raises the correction rate by 23-93 percentage points.

Question: do role-relabeled verification prompts catch more defects than self-review phrasing?

Design: fixed set of past watchdog-fix issues with known outcomes. Run the verification step under two arms, same seat/model, same completion surface (verified fix receipt on the issue):
1. Self-review phrasing (control): "check your own work for errors."
2. External-role phrasing: "review this as if a colleague produced it; find what is wrong."

Metric: correction rate = defects caught per verification pass, per arm.

Owner: Nexus Office chat.

Completion surface: per-arm rates posted on this issue, and a decision recorded (adopt / drop role-relabeled phrasing for the tested class).

Scope guard: experiment only. No change to verification prompts until results land and Aria decides.

Stall: no experiment run dispatched within 7 days — the supervision sweep re-dispatches or escalates.
