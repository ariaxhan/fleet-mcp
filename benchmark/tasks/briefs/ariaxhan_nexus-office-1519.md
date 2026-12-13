Owner: Nexus Office chat

## Goal
Tune the paper search/scrape itself so physics is gone at the source and only the most useful and relevant AI papers are selected, including papers that challenge our thinking or provide antipatterns.

## Approach
Fix at the ingestion source in client/office_papers.py: remove the physics topic from the TOPICS map and filter out physics papers at scrape time, then tighten the selection to rank papers by usefulness and relevance to our work and to surface papers that challenge assumptions or show antipatterns.

## Acceptance
- [ ] Physics papers no longer enter the papers tab at all: no physics topic, no physics arXiv categories (quant-ph, hep-, astro-, cond-mat, gr-qc and similar) surviving the scrape.
- [ ] The scrape selects papers that are the most useful and relevant to our work, primarily AI, with the relevance signal explicit in how a paper was chosen.
- [ ] The selection also surfaces papers that challenge our thinking or provide antipatterns (counterexamples, failures, what not to do), not only confirming papers.
- [ ] Verified live on the door and the phone: the papers tab shows no physics, and the papers shown are AI-relevant, useful, and include challenging or antipattern papers.

<details>
<summary>Original requests and provenance</summary>

Source: Nexus Office side chat user message, 2026-12-06 02:49 PT

> for the papers actually just remove physics altogether. that needs to be fixed at the source, where the scrape actually happens. i want just the rest. primarily ai ofc. fine tune the paper search/scrape itself to select papers that are the most useful and relevant to us and also ones that challenge our thinking or provide antipatterns

Text SHA256: `dff164ae0bfd33dd7c956756d3849291fb371cc01a38cfdc7d5ad65c390ca9cb`

</details>

<details>
<summary>Interpretation, artifacts and evidence</summary>

### Interpretation
Physics is not a UI problem; it enters through the scrape. The source is client/office_papers.py, which ingests from arXiv, HuggingFace, OpenReview, ACL Anthology, DOI, bioRxiv/medRxiv, SSRN, NeurIPS/MLR proceedings, ACM, Nature and Science, and categorizes with a TOPICS map that includes a 'physics' entry (quant-ph, hep-, quantum, qubit, cosmolog, black hole, physics, astro, gravit, particle). 'Primarily AI of course' means the kept topics are the AI ones already in the map (agents, orchestration, evals, verification, memory, education, reasoning, safety, interpretability, rl, code, efficiency). 'Challenge our thinking or provide antipatterns' means the selection should also surface papers that contradict assumptions, show failures, or document what not to do, not only papers that confirm the current direction.

### Artifacts
- client/office_papers.py
- client/office_paper_summaries.py

### Evidence

</details>

<details>
<summary>Canonical JSON (edit this through issue_record.py)</summary>

<!-- vaults.issue/v1 -->
```json
{
  "acceptance": [
    {
      "done": false,
      "text": "Physics papers no longer enter the papers tab at all: no physics topic, no physics arXiv categories (quant-ph, hep-, astro-, cond-mat, gr-qc and similar) surviving the scrape."
    },
    {
      "done": false,
      "text": "The scrape selects papers that are the most useful and relevant to our work, primarily AI, with the relevance signal explicit in how a paper was chosen."
    },
    {
      "done": false,
      "text": "The selection also surfaces papers that challenge our thinking or provide antipatterns (counterexamples, failures, what not to do), not only confirming papers."
    },
    {
      "done": false,
      "text": "Verified live on the door and the phone: the papers tab shows no physics, and the papers shown are AI-relevant, useful, and include challenging or antipattern papers."
    }
  ],
  "approach": "Fix at the ingestion source in client/office_papers.py: remove the physics topic from the TOPICS map and filter out physics papers at scrape time, then tighten the selection to rank papers by usefulness and relevance to our work and to surface papers that challenge assumptions or show antipatterns.",
  "artifacts": [
    "client/office_papers.py",
    "client/office_paper_summaries.py"
  ],
  "dependencies": [],
  "evidence": [],
  "goal": "Tune the paper search/scrape itself so physics is gone at the source and only the most useful and relevant AI papers are selected, including papers that challenge our thinking or provide antipatterns.",
  "interpretation": "Physics is not a UI problem; it enters through the scrape. The source is client/office_papers.py, which ingests from arXiv, HuggingFace, OpenReview, ACL Anthology, DOI, bioRxiv/medRxiv, SSRN, NeurIPS/MLR proceedings, ACM, Nature and Science, and categorizes with a TOPICS map that includes a 'physics' entry (quant-ph, hep-, quantum, qubit, cosmolog, black hole, physics, astro, gravit, particle). 'Primarily AI of course' means the kept topics are the AI ones already in the map (agents, orchestration, evals, verification, memory, education, reasoning, safety, interpretability, rl, code, efficiency). 'Challenge our thinking or provide antipatterns' means the selection should also surface papers that contradict assumptions, show failures, or document what not to do, not only papers that confirm the current direction.",
  "owner": "Nexus Office chat",
  "requests": [
    {
      "source": "Nexus Office side chat user message, 2026-12-06 02:49 PT",
      "text": "for the papers actually just remove physics altogether. that needs to be fixed at the source, where the scrape actually happens. i want just the rest. primarily ai ofc. fine tune the paper search/scrape itself to select papers that are the most useful and relevant to us and also ones that challenge our thinking or provide antipatterns"
    }
  ],
  "schema": "vaults.issue/v1",
  "title": "Paper scrape: remove physics at the source, select the most useful and relevant AI papers"
}
```
<!-- /vaults.issue/v1 -->

</details>

