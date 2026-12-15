# Research paper, deliverable 7

**State: pre-collection draft. Efficacy UNPROVEN. Acceptance incomplete.**

Aria Han is sole author; Muse provides drafting support. This is a repository working draft, not a final publication. Source inspection revision: `1f11d37bc32a7871edff53219768c6dfdba52305` on 2026-11-22. No `benchmark/`, preregistration tag, scoring output, or independent verification receipt was available in that inspected checkout. No runs were executed by this writing task.

- [Manuscript](manuscript.md): scaffold, provisional methods, writing record, withheld result sections.
- [References](references.bib): only local sources actually consulted; no invented external citations.
- [Evidence map](evidence-map.csv): design decisions separated from withheld empirical claims.
- [Figures](figures/README.md): generation and provenance requirements; no fabricated result assets.
- [Original skeleton](skeleton.md): retained unchanged, including its historical wording. It is not the current manuscript or a certified result.

## Writing and release gates

1. Align provisional methods with PRD v2 and the G0 owner sign-off before build. This manuscript does not certify G0.
2. Freeze protocol identity and independent chronology before any treatment run, pilot included.
3. After verified pilot scoring, add pilot findings, power-derived N, and dated amendments. Preserve the original protocol and separate pilot data.
4. Append contemporaneous batch notes in manuscript Section 5 during every batch. Do not backdate or reconstruct them.
5. After independent verification, populate results and generate assets from archived measurements. Every measured claim needs protocol version/hash, raw IDs, analysis revision, scored-output ID, and receipt.
6. Compare paper, report, and HTML against the same scored outputs. Keep every unsupported effect UNPROVEN on every surface. Finalize only after G3.

## Evidence-map conventions

`DESIGN` rows cite planned values and need no fabricated raw IDs or verification receipts. `UNPROVEN` rows are withheld result families, not certified measurements. Empty provenance cells explicitly mean unavailable. Add a distinct claim ID for each measured quantity, including figure/table cells and denominators, when verified evidence exists. Use immutable archive IDs rather than mutable paths alone. A code review of this draft cannot supply a benchmark verification receipt.

## Validation and remaining acceptance

At the source revision, the repository defines no package manifest, Makefile, justfile, test runner, paper renderer, figure generator, or documented capture command. Documentation checks can verify links, CSV structure, bibliography keys, whitespace, and the no-em-dash rule; they cannot substitute for experiment verification.

Scaffold and provisional methods are present before collection as observed locally. Full-experiment coverage, measured figures and tables, verified results, quantitative provenance, and paper/report/HTML agreement remain incomplete pending the gated upstream experiment and independent verification. No deployment is needed for this Markdown draft; the landed GitHub commit is its review surface. No final publication is authorized before verification.

Validation for this draft: local link resolution, evidence-map CSV shape and unique claim IDs, bibliography keys, sole-author labeling, no fabricated receipts, and the no-em-dash rule passed. `git diff --check` passed. A requested separate draft review could not start because the agent service returned `invalid thread-store request: no rollout found`; no independent review or benchmark certification is claimed.

Concurrent-surface follow-up: report/report.md, report/scored.json, and docs/report/index.html now exist. Their pending result state agrees with this manuscript's UNPROVEN verdict. The HTML generator's documented `python3 docs/report/build.py --check` checks scaffold drift only, not experimental validity. A concurrent prerequisite-failure verification receipt records NOT CERTIFIED, not verified measurements. Its staged files belong to issue #37 and are not part of this paper change.

## Continuation disposition, 2026-11-23 (UTC)

The previous attempt successfully landed the methods draft at `058a5ac75a5289a64ab7a32338437749e8d5ad99`. It did not complete the experiment-dependent acceptance and returned an empty blocker. Its failed `agentdb write-end` invocation was subsequently corrected; that CLI error did not undo the landing. Do not repeat the draft creation, invent measurements, or count the scaffold as a finished paper.

Current primary evidence: [pilot NOT RUN](../docs/pilot-status.md), [confirmatory NOT RUN](../docs/confirmatory-status.md), and [independent verification NOT CERTIFIED](../benchmark/verification/receipt.md). The remote `bench-prereg-v1` lookup returns no tag. The owner-evidence inbox ask `20261123T010940Z_b285f0` was answered by Muse in reply `20261123T011431Z_73cfae`, dated 2026-11-23T01:14:31Z. Read it with `python3.12 -m runner muse show 20261123T011431Z_73cfae` from the canonical nexus-office checkout. The earlier continuation incorrectly described the ask as unanswered.

Reply verification on resumption: Muse confirms no owner-side freeze exists, G0 has not passed, and later phases are held behind their gates. Independent inspection of `6ece3104640647b7d079f725c0629069e9e5182d` agrees: `PRD.md` remains Draft for review, `report/scored.json` declares `frozen: false`, the remote freeze tag is absent, and the benchmark tree contains only prerequisite verification records. GitHub main's manuscript retains NOT CERTIFIED and UNPROVEN; `python3 docs/report/build.py --check` passes as a scaffold check. The reply supplies sequencing information, not missing measurements or certification. No duplicate ask, experiment, freeze, or publication was performed.

| Issue acceptance | Current disposition |
|---|---|
| Full experiment and writing gates | Incomplete: pre-collection methods only; no pilot or batch evidence |
| Generated measured figures and tables | Incomplete: archived measurements unavailable; no empirical assets generated |
| Results only from verified scoring | Withheld correctly; verified scoring unavailable |
| Quantitative claim provenance | Design rows and UNPROVEN placeholders only; empirical mapping incomplete |
| UNPROVEN across paper, report, HTML | Labels agree; HTML scaffold drift check passes; no efficacy claim authorized |

The owner-reserved prerequisite is the Unified MCP Server chat's implementation-ready G0 sign-off ([execution plan Section 3.1](../docs/execution-plan.md#31-phase-0-revision-first)). This paper task cannot manufacture that sign-off. After revision and sign-off, the upstream build, frozen preregistration, captured experiments, and separate verification must supply real evidence before the paper can finish. Missing prerequisites are not a measured negative result or a data-loss event. This continuation records the incomplete acceptance explicitly and leaves issue #40 open.

## PRD v2 alignment, 2026-11-23 (UTC)

Inspected source: `dfd8900` on origin/main. Revision issues #2 through #10 are now CLOSED (source: GitHub issue API inspected this attempt); the PRD declares v2 in revision and contains dated R1-R8 notes. Earlier v1 descriptions above are historical inspection records. Updated manuscript system and methods to the revised R1, R2 and R5 contracts. This does not assert G0 or final protocol registration.

Current remote tag inventory contains no `bench-prereg-v1`; the tracked benchmark tree contains verification records, with no raw-data index or scoring implementation. The existing receipt remains NOT CERTIFIED. Full-experiment acceptance remains incomplete; no result assets were generated. Owner gate evaluation requested through Muse inbox message `20261123T013032Z_e78484`, with the newly closed revision issues as evidence. No experiment or publication was repeated.

## Results pass, 2026-12-15 (UTC)

Source revision `2b501bd`. Manuscript Sections 5 to 9 and the abstract now carry the scored results from `report/scored.json` (sha256 `8069fef1865727e8fd6313f14ffcb73681bdcebaa213103225286f5c557232f6`), with the independent verifier's receipt: numeric reproduction PASS, archive completeness FAIL, verdict **NOT CERTIFIED**. H1 (tokens) and H4 (correctness) stay **UNPROVEN**. `figures/make_figures.py` generates `table1_outcomes.csv` and `fig1_h1_h2_forest.svg` from the scored output. Evidence-map rows R01 to R11 map each measured claim; their status MEASURED-NOT-CERTIFIED means scored and numerically reproduced but not certified. This supersedes the earlier "no results" dispositions above. The paper is not final: G3 requires reissuing verification after the archive sweep. `report/report.md` and `docs/report/index.html` still show the pre-collection shape and must be regenerated by their owners from the same scored output.
