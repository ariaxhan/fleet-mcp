## Required human review

Consent v1.1.0 and EN/KO/ES privacy/terms copy are live after PR #302. The production `consent_versions.lawyer_approved` flag is still `0`; no attorney sign-off has been recorded.

Counsel should review the live copy at `/v/<slug>/`, `/privacy/`, and `/terms/` against the actual retention and sharing behavior: 30-day minor deletion from live and archive storage; event media archive after the 48-hour grace and purge after 90 days; public event boards and share links; separate optional adult email marketing consent and unsubscribe; parent/guardian age gate; and any venue or jurisdiction-specific notice obligations.

Record the reviewer, date, approved language/version, and any required edits. Only then set the approval flag for the reviewed version. Do not mark this issue complete from passing code tests alone.

The original pilot-agreement, owner-card, and launch checklist items are historical pilot prep, not current software defects. If a new client requires those assets, track that client deliverable separately.
