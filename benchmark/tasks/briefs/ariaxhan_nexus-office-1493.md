## Failure

Ask worker failed; durable producer evidence:

```json
{
  "reply_id": 1000000167,
  "conversation": "c-8043f592ef95474d",
  "account": "personal-codex",
  "reason": "recover: Reply worker exited with code 1 before finishing",
  "timestamp": 1796530810.7961862
}
```

## Acceptance

- [ ] Identify and repair the recorded Ask failure.
- [ ] Verify a real Ask reply completes through the affected account.
- [ ] Preserve failure visibility and per-reply deduplication.

