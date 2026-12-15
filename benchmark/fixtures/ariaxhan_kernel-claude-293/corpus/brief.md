### Do what

Restrict .github/workflows/claude.yml's comment-triggered events (issue_comment, pull_request_review_comment, pull_request_review) so the write-capable Claude agent job only runs for comments from the repo owner/collaborators/members, not any GitHub user who comments "@claude" on an issue or PR.

**What should be built?**
Restrict .github/workflows/claude.yml's comment-triggered events (issue_comment, pull_request_review_comment, pull_request_review) so the write-capable Claude agent job only runs for comments from the repo owner/collaborators/members, not any GitHub user who comments "@claude" on an issue or PR.

Context: this repo is public (confirmed via gh repo view --json visibility -> PUBLIC). claude.yml's if: condition for issue_comment/pull_request_review_comment/pull_request_review only checks contains(..., '@claude') with no author_association (or equivalent) check, yet the job grants contents: write, pull-requests: write, and issues: write. Any external GitHub user can open an issue or comment on any PR in this repo, include the string "@claude", and trigger an agent run with push/PR/issue write access using that untrusted comment body as part of its prompt.

Fresh evidence (Dec 2026 research on GitHub Actions AI-agent security): current consensus guidance is to "treat every source of repository content -- PR titles, issue bodies, code comments, commit messages -- as untrusted input," and that "an agent that reviews code for security issues does not need push access; restricting available tools reduces the consequences of successful prompt injection." This repo already shows awareness of the adjacent risk class: test-autofix.yml's gate job carries a detailed comment explaining a deliberately read-only, no-checkout design specifically to dodge an untrusted-ref confusion a security scanner flagged. claude.yml's comment/review triggers don't yet have the equivalent authorization check.

Note on scope: the issues: types: [opened, assigned, labeled] trigger is NOT part of this gap -- it already effectively requires the claude label, which only a collaborator can apply. The gap is specifically the three comment/review-triggered events, which fire on unauthenticated free-text from any commenter.

**Files likely affected**
- .github/workflows/claude.yml

**Scope**
Small (1-2 files)

**Done when**
- [ ] The if: condition for issue_comment, pull_request_review_comment, and pull_request_review additionally requires github.event.comment.author_association (or .review.author_association) to be OWNER, MEMBER, or COLLABORATOR
- [ ] Reading the updated workflow logic confirms a "@claude" comment from a non-collaborator account would not satisfy the if: condition (a live external-account test isn't available from this session)
- [ ] A short comment in the workflow documents why the gate exists, matching test-autofix.yml's documentation style

**Additional context**
Prior art: .github/workflows/test-autofix.yml's gate job and its inline comment on the untrusted-checkout risk class. The issue closed 2026-12-05 that hardened concurrency/timeout/least-privilege permissions on this same workflow did not add a trigger-authorization check -- this is a distinct gap from what that issue fixed.

### Who can do it

lane


