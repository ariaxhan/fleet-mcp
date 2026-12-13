## Failure

Ask worker failed; durable producer evidence:

```json
{
  "reply_id": 1000000147,
  "conversation": "c-22a794cb9da143fa",
  "account": "personal-codex",
  "reason": "_answer_turn empty-answer: backend returned nothing usable (personal-codex): The flooding text is also stored in existing posts: a cheetah story, for example, has an unrelated flood warning prepended to its generated summary. The original story text is intact. I’m removing those contaminated overlays while preserving the originals and a private backup.",
  "timestamp": 1796413002.958405
}
```

## Acceptance

- [ ] Identify and repair the recorded Ask failure.
- [ ] Verify a real Ask reply completes through the affected account.
- [ ] Preserve failure visibility and per-reply deduplication.

