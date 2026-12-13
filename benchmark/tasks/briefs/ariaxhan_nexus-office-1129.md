Defect: the Office door's Projects section is broken on the surface Aria actually uses, while the health endpoint self-reports ok.

Evidence (watchdog run 1560, 2026-11-16T06:34-06:35Z, phone path https://office.tail4f309a.ts.net via VM tailnet proxy):
- GET /api/projects -> HTTP 500, body {"error": "AttributeError: module 'office_system' has no attribute 'sqlite3'"} — twice, 7.0s then 1.0s, identical error.
- In the same run: GET /api/health -> HTTP 200 ok:true, snapshot_fresh:true, snapshot_at 2026-11-16T06:29:29Z, revision 794d030e2ef6465418f5514a9313f8991a9dcc78 (loopback and phone path agree).
- Sibling sections healthy in the same run: /api/feed HTTP 200, 40 items, checked_at 1794810847 fresh; /api/board HTTP 200, state:ok, 60 posts, total 21470, observed_at 1794810848 fresh.
- So this is a projects-section-only application defect (missing sqlite3 attribute on office_system), not a door-down or Serve fault. The health endpoint does not cover it.

Owner: Nexus Office chat — Studio fix lane (door / Serve / client surfaces).

Completion surface — where the fix is proven: GET /api/projects through the phone path (https://office.tail4f309a.ts.net) returns HTTP 200 with a parseable projects payload (and the door's health endpoint still answers ok with a fresh snapshot through the phone path).

Stall: no fix dispatched by the next supervision sweep — the sweep verifies this issue on its surface and acts in the run that finds it stalled.

## Acceptance

- [ ] GET /api/projects through the phone path (https://office.tail4f309a.ts.net) returns HTTP 200 with a parseable projects payload.
- [ ] The door's health endpoint still answers ok with a fresh snapshot through the phone path.

