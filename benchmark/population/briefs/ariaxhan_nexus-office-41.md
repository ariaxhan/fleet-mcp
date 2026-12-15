🔧 ready to build

**In one line:** the window is one fixed split with status-coloured dots, so two desks cannot be compared and no desk is recognisable by its face.

| | |
|---|---|
| Panes | `HSplitView`, resizable; presets Focus · Compare · Minimal |
| Compare | two desks open at once; a desk can be dragged into either pane |
| Face | deterministic colour per desk, no two alike, editable by picker and strict `#RRGGBB` |
| Status | a badge at the top-right of the face, not the face colour itself |

**Need**
- [ ] palette uniqueness + hex parsing unit-tested
- [ ] `app-compare.png` framing added to `scripts/shoot.sh`
- [ ] decide: reuse the 3d villager avatars as faces, or colour discs only

<details><summary>Why the status badge moves off the face</summary>

Today the dot carries status, so every desk in a given state looks identical and no desk has an identity. Splitting them gives one glyph per question: which desk is this, and what is it doing.
</details>