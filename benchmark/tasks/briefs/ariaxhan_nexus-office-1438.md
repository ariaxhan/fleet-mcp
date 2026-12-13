What: Add pull request review to the Office app. List open PRs per repo, and open a PR to see its diff using the same diff rendering as the commit history view.

Why: Aria wants to review PRs in the app without going to GitHub. The diff renderer already exists for commit history, so reuse it.

Origin: Aria, Dec 3 11:17 PT, main chat, verbatim: "allow me to review pull requests within the app w the same diff thing as commit history and stuff its the same thing"

Scope: PR list per repo; opening a PR shows its diff with the same rendering as the commit history diff; files changed, additions, deletions. Review actions (approve, comment, merge) are NOT in this issue; that is a separate decision.

## Acceptance
- [ ] Open PRs are listed in the Office app, per repo
- [ ] Opening a PR shows its diff using the same rendering as the commit history diff view
- [ ] Diff shows files changed, additions, and deletions
- [ ] Verified on the app on her phone

