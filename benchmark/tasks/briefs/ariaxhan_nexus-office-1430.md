Owner: Nexus Office chat.

In one line: The issue detail view renders the issue body as one big plain-text blob. Render it as formatted markdown instead, with headers, bullets, bold, system fonts, and proper hierarchy.

Goal: Tapping any issue in the Office shows a readable detail: section headers, bulleted lists, bold labels, and body text in the Office system fonts, matching the Theme and Palette used elsewhere in the app. No more single unformatted block.

Why: Aria, Dec 3 09:06 PT, main chat: the detail box is one big blob; make it properly formatted with headers, bullets, fonts, bold. The demo issues carry structured bodies (template sections, acceptance checklists), and the blob hides that structure.

## Acceptance

- [ ] The issue detail renders markdown: headers, bullets, numbered lists, bold, and links
- [ ] Body text uses the Office system fonts and Theme/Palette, matching the rest of the app
- [ ] Acceptance checklists render as checkable items, not plain text
- [ ] Verified on the app on a demo issue (muse-asks #90) and on a normal issue
- [ ] Long bodies scroll cleanly with no overflow and no clipped text
