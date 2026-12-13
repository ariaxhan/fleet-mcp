Owner: Nexus Office chat.

In one line: In the Feed, a story card's body text wraps around its image and uses the full card width, instead of being stuck in a narrow left column with empty space under the image.

Goal: A Feed story card reads like a compact article card: the image sits with the text flowing around it, the body uses the full width of the card, and there is no large empty area on the right below the image.

Why: Aria, Dec 2 23:18 PT, main chat (with a screenshot of the Feed): "i want the text on this to wrap around the image rather than being stuck on the left like this." The screenshot shows the Codex and Claude Code changelog cards with the image top-right and all the text squeezed into the left ~60 percent, leaving the right side below the image empty.

Origin: Aria, Dec 2 23:18 PT, main chat, with a screenshot. Filed for the runner to build.

What to change (file app/Shared/Feed.swift): the compact story card (the HStack at about line 218) lays out a text VStack on the left and a 96x96 StoryImage on the right. The text never leaves the left column, so the body, the "Why it matters" lines, and the bullets all stop short and the space under the image is wasted. Restructure the card so the text wraps around the image: the headline and opening lines sit beside the image, and the body continues across the full width underneath it. Keep the image visible and the card tappable to open the story. Keep the source line, title, published time, and the body/points content exactly as they are; only the layout changes.

## Acceptance
- [ ] On a Feed story card, the body text flows around the image and uses the full card width; it is not confined to a left column.
- [ ] There is no large empty area on the right below the image.
- [ ] The image stays visible at its current size and position (top-right of the card).
- [ ] The source, title, published time, body, and bullet points are all still shown, with the same content.
- [ ] Tapping the card still opens the story.
- [ ] Verified on the app (iPhone): the Codex and Claude Code cards from Aria's screenshot read with text wrapping around the image.

