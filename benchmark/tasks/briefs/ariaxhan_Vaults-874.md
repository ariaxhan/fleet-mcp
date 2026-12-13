The scheduled job `com.vaults.doctor` reported a fault (`internal disk 12% free (<15%): run repo-offload floor, see storage.md`).

Evidence:

```
Doctor check failed; owning repair lane/seat unconfirmed; diagnose, fix and verify this check.
```

## Acceptance

- [ ] The cause is fixed and `com.vaults.doctor` runs clean on its next scheduled run (runner status shows rc 0)

<!-- fault-intake:edfab5e2fa928358 -->
