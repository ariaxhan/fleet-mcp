Every snapshot build: `client/sources/tower.py:31` calls `tower_board.card(data)`, but `tower_board` has no `card` function — `AttributeError: module 'tower_board' has no attribute 'card'`, caught by the sections fallback, so the tower section renders its fallback card while its data (state ok) is intact.

Found during the #1180 snapshot-builder verification (sections.read_all with the live door env; read state ok, card raises).

Owner: Nexus Office chat — Studio fix lane (client surfaces). Completion surface: the tower section's card renders without the fallback in a live snapshot.

Possibly fallout from the Nov 15 Tower deletion — the card function may have been removed with the Tower while tower.py still calls it. The fix lane decides whether to restore the card or stop calling it.

## Acceptance
- [ ] The tower section card renders in a live snapshot without the AttributeError fallback
- [ ] No tower-section error in a fresh snapshot build

