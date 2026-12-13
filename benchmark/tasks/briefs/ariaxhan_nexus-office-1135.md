Follow-up from nexus-office#1133 (closed by Aria 2026-11-16T07:19:23Z, fixed and verified): runner/intake.py classify() only queues an issue if its body has an Acceptance / Done-when heading AND an unchecked checkbox. Ineligible issues are silently dropped - no task row, no error, no record - which is how 7 open nexus-office issues sat un-ingested with zero trace. Proposal: intake should log dropped refs (or file/flag them) so the next gap is visible instead of silent. Source: closing comment on #1133. Not blocking any close.

## Acceptance

- [ ] The runner intake records the refs of issues dropped by classify(), with the drop reason, in a place a sweep can read (log or record).
- [ ] A newly filed nexus-office issue without an Acceptance section appears in that dropped-refs record within one intake cycle (5 min).

