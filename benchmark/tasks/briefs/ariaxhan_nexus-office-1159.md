## Context

Aria asked that the Ask tab render markdown and HTML properly, and that the agent generate both as appropriate to show her things and ask her things interactively.

## Scope

Implement markdown rendering (tables, lists, headings, code blocks, links) and safe HTML rendering in the Ask tab's message view. The agent's replies should use markdown tables/lists and interactive HTML (option cards, structured displays) where they fit the content. Rendering must work on the phone: readable, no overflow, tappable.

## Acceptance

- [ ] Markdown renders in the Ask tab: tables, lists, headings, code blocks, links (verified with a reply containing each)
- [ ] HTML renders safely (no script execution; sandboxed) and is used where it fits (e.g. option cards, structured displays)
- [ ] The agent generates markdown/HTML as appropriate for interactive show-and-ask (verified by a probe reply that presents options interactively)
- [ ] Rendering is readable on the phone: no horizontal overflow, tappable links/buttons, text legible at the app's font sizes
- [ ] Verified live in the app on the phone

