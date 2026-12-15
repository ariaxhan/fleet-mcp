Office Ask disables Send while an answer is “Working,” so a user must wait before adding the next thought. Make additional messages queue immediately in the same conversation.

Acceptance:
- Keep the composer and Send available during an active answer; show each submitted message immediately with a clear queued state and preserve its chosen model.
- Persist the queue across app reloads and server restarts. Process turns in order, with one active provider turn at a time and the full preceding conversation as context.
- Show queued, working, completed, and failed states distinctly on Mac and phone. A failed answer must not silently strand later queued messages.
- Prevent duplicate sends when the client retries after a lost response; preserve the draft if submission fails.
- Verify with focused tests for ordering, persistence/recovery, and retry behavior. Keep the test surface small.

Related: #178 (scrolling to the latest message).
