Parent: #94. Prerequisites: #93 and the sandbox scheduler issue under #94.

Deliver one isolated care lifecycle probe.

Done:
- The probe creates a unique sandbox account, records consent, starts a session, verifies the session, deletes the account, then verifies access fails.
- It exceeds the documented sandbox request threshold and verifies the expected rate-limit status and retry metadata.
- Cleanup runs after success, failure, and timeout.
- Evidence contains timestamps, status codes, and redacted identifiers.
- One repository check covers the lifecycle order, rate limit, and cleanup.