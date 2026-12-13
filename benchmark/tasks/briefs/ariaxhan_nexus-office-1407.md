Owner: Nexus Office chat.

In one line: In Browse, every registered repo is tappable and opens a repo detail view with its files, details, commit history, open and closed issues, and PRs.

Goal: Aria can open any registered repo from Browse and see the whole repo at a glance: what files it has, what it is, what changed recently, what is open and closed, and what PRs exist.

Why: Aria, Dec 2 23:18 PT, main chat: "for all registered repos, i want to be able to click on them in browse and see all of their files, details, commit history, open/closed issues, prs." Browse today shows workspaces and categories, and a workspace has a "Commits across registered repositories" link, but there is no per-repo view. A repo is the unit she thinks in; Browse should open it.

Origin: Aria, Dec 2 23:18 PT, main chat. Filed for the runner to build.

What to change:
- Browse lists every registered repo (from the work registry, the same source as the All open work inventory), so a repo is findable and tappable from Browse.
- Tapping a repo opens a repo detail view with: (a) its files (a browsable file tree, with a way to open a file), (b) its details (description, default branch, visibility, and the registry info that applies), (c) its commit history (recent commits with message, author, and time), (d) its open issues, (e) its closed issues, (f) its PRs (open and closed).
- The data is live from GitHub through the server (the same GitHub access the All open work inventory uses), not a stale snapshot. A repo with no readable identity is not listed (it is not supposed to be there).
- The detail view uses the Office theme and the Office font, consistent with the rest of the app.

## Acceptance
- [ ] Every registered repo with a readable identity appears in Browse and is tappable.
- [ ] Tapping a repo opens a detail view showing its files (browsable tree), its details, its commit history, its open issues, its closed issues, and its PRs.
- [ ] A repo with no readable identity is not listed.
- [ ] The files, commits, issues, and PRs shown are live from GitHub (a newly opened issue or a new commit appears after a refresh).
- [ ] The detail view matches the Office theme and font.
- [ ] Verified on the app: opening ariaxhan/modelmind from Browse shows its files, its commits, its open and closed issues, and its PRs.

