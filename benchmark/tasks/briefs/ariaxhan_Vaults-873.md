The scheduled job `com.vaults.doctor` reported a fault (`internal disk 15% free (<25%): run repo-offload sweep, see storage.md`).

Evidence:

```
Doctor check failed; owning repair lane/seat unconfirmed; diagnose, fix and verify this check.
```

## Acceptance

- [ ] The cause is fixed and `com.vaults.doctor` runs clean on its next scheduled run (runner status shows rc 0)

<!-- fault-intake:433f33dc4c79144e -->
