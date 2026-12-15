Parent: #92. Depends on: stable check IDs and repair owners.

Done:
- Each failed check resolves its repository from the canonical registry.
- Reconciliation finds the repair issue by a machine-readable stable check marker.
- No match creates one issue with current failure evidence and `ready` plus `p0`.
- One match updates current evidence, reopens a closed recurrence, and restores `ready` plus `p0`.
- Repeated identical runs create no duplicate issues.