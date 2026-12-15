Origin: trajectory-judge, arXiv:2609.00038. Finding: outcome-only judges are fooled by silent faults — a trajectory can reach the right outcome while hiding a fault. Paired discrimination (comparing a good trajectory against a faulty one) scores a checker on its ability to tell them apart.

Question: do Nexus checkers catch silent faults, or do they pass trajectories that merely end right?

Design: fixed set of trajectory pairs — one clean, one carrying a known silent fault, both reaching the same outcome. Score each checker under two arms, same seat/model:
1. Outcome-only scoring (control): judge the outcome.
2. Paired-discrimination scoring: judge which trajectory in the pair carries the fault.

Metric: discrimination accuracy per checker; silent-fault catch rate per arm.

Owner: Nexus Office chat.

Completion surface: per-arm rates posted on this issue, and a decision recorded (adopt / drop paired-discrimination scoring for the tested class).

Scope guard: experiment only. No change to checker scoring until results land and Aria decides.

Stall: no experiment run dispatched within 7 days — the supervision sweep re-dispatches or escalates.
