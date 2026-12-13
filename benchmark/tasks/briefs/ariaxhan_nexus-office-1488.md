Owner: Nexus Office chat

## Goal
The finding is recorded as a design reference with its concrete application, and the verdict (adopt, adapt, or no change) is recorded with evidence the next time the relevant path is touched.

### Deadline
2026-12-18T10:00:00-08:00

## Acceptance
- [ ] The finding, its concrete application, and the verdict (adopt, adapt, or no change) with evidence are recorded in this issue.

## Layer 1 - Source record (verbatim)

Source: https://github.com/ariaxhan/nexus-office/issues/1488 (Research Digest / briefing reader)

> Finding: With an execution-based verifier, a 3B-active MoE model went from 0% single-attempt to 93.8% on 640 tasks inside an execution-verified agent loop; the verifier-gated cascade (cheap fine-tuned 7B first, harness only on rejection) reached 98.9% at a third of the harness compute. Concrete application: The runner verification path should test this exact shape: cheap first attempt, expensive execution-verified harness only on verifier rejection. The gating question is whether our verification step is a crisp automated check or a judgement call; the cascade only pays off in the former case.

Text SHA256: `15a2c19d6ad5b132e5aeebc5a78070baf939599fd8113e7c102e2df0d1789a28`

## Layer 2 - Engineered instruction

### Do what
Record this finding as a design reference for the runner and eval work: The runner verification path should test this exact shape: cheap first attempt, expensive execution-verified harness only on verifier rejection. The gating question is whether our verification step is a crisp automated check or a judgement call; the cascade only pays off in the former case. Record the verdict (adopt, adapt, or no change) with the evidence, in this issue, so the next lane touching the relevant path can use it without re-reading the paper.

### Done when
The finding, its concrete application, and the verdict (adopt, adapt, or no change) with evidence are recorded in this issue.

### Non-goals
- Do not change the runner or the evals in this issue; this is a reference with a verdict.
- Do not adopt on the paper or announcement alone.

### Key files
- runner/verify.py (nexus-office; the verification path this references)

### Constraints
- A preprint is not peer-reviewed; record its limits alongside the finding.
- The finding is a design input, not a defect; no action is required unless the relevant path is under revision.

### Prior work
- nexus-office #1488 (this record)
- Source: arXiv:2612.04403 (Harness or Fine-Tuning? Execution-Verified Agents for Qiskit-to-CUDA-Q Porting).

### Route
Studio lane (research reference work).

### Simplify
Exempt. This is a reference; there is nothing to delete.

### Concrete example
Finding: With an execution-based verifier, a 3B-active MoE model went from 0% single-attempt to 93.8% on 640 tasks inside an execution-verified agent loop; the verifier-gated cascade (cheap fine-tuned 7B first, harness only on rejection) reached 98.9% at a third of the harness compute. After this work, a lane touching the relevant path reads this issue and finds the application and the verdict, not just the paper link.

### Known failure modes
- A reference filed without a verdict gets re-read from scratch every time; the verdict is the deliverable.

### Who can do it
lane

### Deadline
2026-12-18T10:00:00-08:00

## Interpretation
Every claim in the engineered instruction traces to the verbatim source record above or to a cited, verified record. Gaps are flagged, not filled; where the exact words are not on file the request is recorded as 'not on file'.

### Artifacts
- runner/verify.py (nexus-office; the verification path this references)

### Evidence
- Source: arXiv:2612.04403 (Harness or Fine-Tuning? Execution-Verified Agents for Qiskit-to-CUDA-Q Porting).

### Never contains
- Guessing
- Summaries of summaries
- Invented details
- Interpretation burden
- Cross-references as substance
- Multiple jobs
- Over-explanation
- Shorthand

<details>
<summary>Canonical JSON (edit this through issue_record.py)</summary>

<!-- vaults.issue/v1 -->
```json
{
  "acceptance": [
    {
      "done": false,
      "text": "The finding, its concrete application, and the verdict (adopt, adapt, or no change) with evidence are recorded in this issue."
    }
  ],
  "artifacts": [
    "runner/verify.py (nexus-office; the verification path this references)"
  ],
  "deadline": "2026-12-18T10:00:00-08:00",
  "dependencies": [],
  "evidence": [
    "Source: arXiv:2612.04403 (Harness or Fine-Tuning? Execution-Verified Agents for Qiskit-to-CUDA-Q Porting)."
  ],
  "goal": "The finding is recorded as a design reference with its concrete application, and the verdict (adopt, adapt, or no change) is recorded with evidence the next time the relevant path is touched.",
  "instruction": {
    "constraints": [
      "A preprint is not peer-reviewed; record its limits alongside the finding.",
      "The finding is a design input, not a defect; no action is required unless the relevant path is under revision."
    ],
    "deadline": "2026-12-18T10:00:00-08:00",
    "do_what": "Record this finding as a design reference for the runner and eval work: The runner verification path should test this exact shape: cheap first attempt, expensive execution-verified harness only on verifier rejection. The gating question is whether our verification step is a crisp automated check or a judgement call; the cascade only pays off in the former case. Record the verdict (adopt, adapt, or no change) with the evidence, in this issue, so the next lane touching the relevant path can use it without re-reading the paper.",
    "done_when": "The finding, its concrete application, and the verdict (adopt, adapt, or no change) with evidence are recorded in this issue.",
    "example": "Finding: With an execution-based verifier, a 3B-active MoE model went from 0% single-attempt to 93.8% on 640 tasks inside an execution-verified agent loop; the verifier-gated cascade (cheap fine-tuned 7B first, harness only on rejection) reached 98.9% at a third of the harness compute. After this work, a lane touching the relevant path reads this issue and finds the application and the verdict, not just the paper link.",
    "key_files": [
      "runner/verify.py (nexus-office; the verification path this references)"
    ],
    "known_failure_modes": [
      "A reference filed without a verdict gets re-read from scratch every time; the verdict is the deliverable."
    ],
    "layer": 2,
    "non_goals": [
      "Do not change the runner or the evals in this issue; this is a reference with a verdict.",
      "Do not adopt on the paper or announcement alone."
    ],
    "note": "The engineered translation. Every claim traces to the source record above or to cited, verified evidence. A smaller model executes this cold with zero interpretation.",
    "prior_work": [
      "nexus-office #1488 (this record)",
      "Source: arXiv:2612.04403 (Harness or Fine-Tuning? Execution-Verified Agents for Qiskit-to-CUDA-Q Porting)."
    ],
    "route": "Studio lane (research reference work).",
    "simplify": "Exempt. This is a reference; there is nothing to delete.",
    "who_can_do_it": "lane"
  },
  "interpretation": "Every claim in the engineered instruction traces to the verbatim source record above or to a cited, verified record. Gaps are flagged, not filled; where the exact words are not on file the request is recorded as 'not on file'.",
  "never_contains": [
    "Guessing",
    "Summaries of summaries",
    "Invented details",
    "Interpretation burden",
    "Cross-references as substance",
    "Multiple jobs",
    "Over-explanation",
    "Shorthand"
  ],
  "owner": "Nexus Office chat",
  "schema": "vaults.issue/v1",
  "source_record": {
    "layer": 1,
    "note": "Verbatim. Never summarized, never paraphrased, never edited. This is the record of intent.",
    "requests": [
      {
        "source": "https://github.com/ariaxhan/nexus-office/issues/1488 (Research Digest / briefing reader)",
        "text": "Finding: With an execution-based verifier, a 3B-active MoE model went from 0% single-attempt to 93.8% on 640 tasks inside an execution-verified agent loop; the verifier-gated cascade (cheap fine-tuned 7B first, harness only on rejection) reached 98.9% at a third of the harness compute. Concrete application: The runner verification path should test this exact shape: cheap first attempt, expensive execution-verified harness only on verifier rejection. The gating question is whether our verification step is a crisp automated check or a judgement call; the cascade only pays off in the former case."
      }
    ]
  },
  "title": "Record the verifier-gated cascade as a runner design reference. Done when the finding, its application and the adopt/adapt/no-change verdict are recorded here."
}
```
<!-- /vaults.issue/v1 -->

</details>


## Design verdict — verifier-gated cascade

**Verdict: adapt.** Retain as a conditional experiment design when verification/routing is next revised; no runner or eval change now. The paper alone does not justify adoption.

**Finding, independently checked against the primary source:** Appel, [arXiv:2612.04403v1](https://arxiv.org/html/2612.04403v1), abstract and §§5.7–5.9: a 3B-active MoE rises from 0% single-attempt to 93.8% over 640 Qiskit-to-CUDA-Q translation tasks with an execution/reference-state verifier. Fine-tuned 7B first, harness only on verifier rejection reaches 98.9%; 41 initial answers rejected, 34 repaired. Estimated inference compute is 21.3 versus 62.8 TFLOP/task, about one third. The simulated cascade (99.1%, 16.4 TFLOP/task) is distinct from this real cascade.

**Concrete application:** on the next relevant revision, compare cheap-only, harness-only and cheap-first/verifier-rejection escalation on identical held-out runner tasks with independent executable acceptance oracles, including shifted inputs. Measure false accepts, acceptance, rejection/escalation rate, total cost/compute and latency including verification/retries. Compare repair with fresh-start escalation. Accept cheap results only after an oracle pass; unavailable verification remains unverified. Adopt only after local evidence preserves quality and reduces total cost. Keep judgment-dependent tasks on existing verification until a reliable oracle exists.

**Runner evidence:** at checkout base `8efc2d9`, `runner/verify.py:preflight` delegates to SDK `loop.verify`, with completion owned by the daemon. `runner/sdk_binding.py:_epic_judge` publishes before verification. SDK `loop.verify` checks ancestry and delegates to registered workspace verification; its fallback accepts GitHub URLs or checks live URL/text and fresh PNGs. Those checks do not establish all semantic acceptance criteria. `runner/workspace.py` is absent; the implementation is now `runner_sdk/workspace.py`, whose registered hooks can provide authenticated proof. A universal crisp correctness oracle is not on file; publication failure is not model rejection.

**Limits:** preprint, not peer-reviewed; results not independently reproduced here. Quantum translation has executable reference programs; matching a source does not prove intended-specification correctness. Tool-use training and distribution shift matter. Ablations cover only 60 tasks, endpoints changed, and the API reference is author-written (§7). Compute estimates do not establish runner latency or billed savings. No evidence establishes transfer to UI or subjective judgment.

**Durable artifact:** `docs/verifier-gated-cascade-1488.md` in the task's exact-commit handoff. No runtime/eval changes. Local-model trial ineligible: documentation only, no existing failing isolated implementation acceptance test. Required runner tests were executed; failures and environment limits are recorded in that artifact. The issue remains open for trusted runner verification and closure.

