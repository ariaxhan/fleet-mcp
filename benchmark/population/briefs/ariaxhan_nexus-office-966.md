Origin: Self-Correction Bench, arXiv:2507.02778. Finding: models show a blind spot on self-review — 64.5% of errors go uncorrected. Appending a single "Wait" cue before the review step cuts the blind spot by 89.3%, with no training.

Question: does a "Wait" beat in the verification step catch more real defects in Nexus lanes?

Design: fixed set of past watchdog-fix issues with known outcomes. Run lanes under two arms, same seat/model, same +2h deadline, same completion surface (verified fix receipt on the issue; stale-premise stops count as failures, not exclusions):
1. Verification prompt as-is (control).
2. Verification prompt with a "Wait" beat inserted before the review step.

Metric: blind-spot rate = known defects missed on the first verification pass, per arm; fix-receipt rate per arm. Positive = the beat earns its place in verification prompts.

Owner: Nexus Office chat.

Completion surface: per-arm rates posted on this issue, and a decision recorded (adopt / drop the beat for the tested class).

Scope guard: experiment only. No change to verification prompts until results land and Aria decides.

Stall: no experiment run dispatched within 7 days — the supervision sweep re-dispatches or escalates.
