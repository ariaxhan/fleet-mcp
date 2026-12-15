Parent: #92. Depends on: #87.

Done:
- Every deterministic probe result carries a stable check ID.
- A canonical registry maps every check ID to exactly one GitHub repository.
- Duplicate IDs, missing IDs, and missing owners fail validation.
- Check IDs remain unchanged when result text or evidence changes.