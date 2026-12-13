The scheduled job `com.aria.heartbeat-supervisor` reported a fault (`com.aria.ollama-serve`).

Owner: Nexus Office chat

Evidence:

```
[heartbeat] com.aria.ollama-serve still wedged after 5 restart attempts (last exit 0)
```

## Acceptance

- [ ] The cause is fixed and `com.aria.heartbeat-supervisor` runs clean on its next scheduled run (runner status shows rc 0)

<!-- fault-intake:3be25c1bcb279753 -->

### Who can do it

lane

