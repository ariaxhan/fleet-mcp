**Problem.** A write-access collaborator's Claude told them to "go to GitHub" to merge. Root cause: PR #147's body still had the template placeholder `Closes #<!-- replace with issue number -->` unfilled, so the `require-closes` CI check failed and the PR showed as UNSTABLE. The only *required* check (`check`) was green, so it was actually mergeable — but a red non-required check made the local agent punt to the GitHub UI.

Auto-merge was never the problem: `allow_auto_merge` is true, branch protection is `strict=false` with 0 required reviews. The PR just never had auto-merge *enabled* and the body never linked an issue.

**Fix.**
- `npm run merge` (`scripts/merge.sh`): finds the current branch's open PR, validates/sets `Closes #N`, enables squash auto-merge + delete-branch. One command, never the GitHub UI.
- `npm run merge <issue#>` fills the `Closes #N` line for you (kills the placeholder failure mode).
- Documented canonical CLI merge path in `.github/CONTRIBUTING.md` + project `CLAUDE.md` so agents stop reaching for the UI.