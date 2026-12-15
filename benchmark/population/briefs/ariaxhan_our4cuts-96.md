Per-operator admin scoping: booth owners manage only their own booths via the same admin panel.

**Scope (locked with Aria):**
- New `client_access(email, client_type, client_slug)` — many-to-many.
- Operators self-register (existing auth); super-admin greenlights by attaching email to booth(s).
- Authorization sweep across all `/api/admin/*`: operators act only on owned booths.
- Super-admin only: create client, change client-type, billing, grant access.
- Operator full management of owned booths (moderate/delete, sessions, contacts, extend, settings incl. coupon).

Acceptance: operator sees only their booths; others → 403; super-admin sees all + grants access by email.