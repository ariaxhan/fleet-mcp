Owner: kernel-claude lane

## Goal
Land the workflow YAML fixes and regression tests on main so that claude.yml parses cleanly, accepts workflow_dispatch from github-actions[bot] as well as the repository owner, and maintenance.yml, research-scout.yml, and self-improve.yml explicitly dispatch claude.yml after creating a claude-labeled issue with accurate claims.

### Deadline
2026-12-13T10:00:00-08:00

## Acceptance
- [ ] `.github/workflows/claude.yml` parses with `yaml.safe_load` without truncating `prompt:` at `#{0}`, allows `workflow_dispatch` for `github.repository_owner` and `github-actions[bot]`, and scopes `allowed_bots` to `github-actions[bot]` on `workflow_dispatch` while preserving trusted-author comment/review checks
- [ ] `.github/workflows/maintenance.yml`, `.github/workflows/research-scout.yml`, and `.github/workflows/self-improve.yml` grant `actions: write`, explicitly run `gh workflow run claude.yml --repo "$GITHUB_REPOSITORY" --ref main -f issue="$ISSUE_NUMBER"` after successful `gh issue create`, report/fail on dispatch failure, and replace untrue "auto-trigger" claims
- [ ] CHECK: `python3 -m unittest discover -s tests -p test_claude_dispatch.py && bash tests/run-tests.sh` exits 0

## Layer 2 - Engineered instruction

### Do what
Fix `.github/workflows/claude.yml` so the `prompt:` input uses a folded YAML block scalar (`>-`) instead of an unquoted plain scalar (currently line 61 truncates at ` #{0}` as a YAML comment, causing GitHub Actions HTTP 422 `The expression is not closed` on every dispatch and push failure on main), allow `github-actions[bot]` alongside `github.repository_owner` in the `workflow_dispatch` job gate, and pass `allowed_bots: ${{ github.event_name == 'workflow_dispatch' && 'github-actions[bot]' || '' }}` to `anthropics/claude-code-action`. Update `.github/workflows/maintenance.yml`, `.github/workflows/research-scout.yml`, and `.github/workflows/self-improve.yml` to add `actions: write` under `permissions:`, explicitly dispatch `claude.yml` with `gh workflow run claude.yml --repo "$GITHUB_REPOSITORY" --ref main -f issue="$ISSUE_NUMBER"` after each successful `gh issue create` with label `claude` (failing the run if dispatch fails without re-creating the issue), and replace untrue "auto-trigger" claims. Update `tests/test_claude_dispatch.py` to cover YAML parsing of all four workflows, the non-truncated `prompt:` expression, the owner-or-workflow-bot dispatch gate, scoped `allowed_bots`, and the dispatch/failure-handling assertions in the three filing workflows.

### Done when
All four workflow files and `tests/test_claude_dispatch.py` are updated, parse cleanly with `yaml.safe_load`, pass `python3 -m unittest discover -s tests -p test_claude_dispatch.py` and `bash tests/run-tests.sh`, and are committed ready for trusted-runner publication to main.

### Non-goals
- Do NOT run a live firing test on main in this issue (live firing verification against main is owned by ariaxhan/kernel-claude#295 once this issue lands)
- Do NOT change what maintenance, research-scout, or self-improve file or widen comment/review author allowlists in claude.yml
- Do NOT add em dashes

### Key files
- `.github/workflows/claude.yml`
- `.github/workflows/maintenance.yml`
- `.github/workflows/research-scout.yml`
- `.github/workflows/self-improve.yml`
- `tests/test_claude_dispatch.py`

### Constraints
- Keep `issue_comment`, `pull_request_review_comment`, and `pull_request_review` restricted to `OWNER`, `MEMBER`, `COLLABORATOR`
- Keep `allowed_bots` empty on non-dispatch events (`allowed_bots: ${{ github.event_name == 'workflow_dispatch' && 'github-actions[bot]' || '' }}`) and never set `allowed_bots: '*'` or `allowed_non_write_users`
- Verify parsed YAML values with `yaml.safe_load`, not string checks alone: confirm `jobs.claude.steps[-1].with.prompt` contains both `${{`, `}}`, and `Implement issue #{0}`
- Keep `gh issue create` arguments unchanged in the three filing workflows; capture `ISSUE_URL=$(gh issue create ...)` and `ISSUE_NUMBER=${ISSUE_URL##*/}` before dispatching `gh workflow run claude.yml --repo "$GITHUB_REPOSITORY" --ref main -f issue="$ISSUE_NUMBER"`

### Prior work
- Verified live on main (`85bb99b`): `gh workflow run claude.yml --repo ariaxhan/kernel-claude -f issue=295` fails with `HTTP 422: Invalid Argument - failed to parse workflow: (Line: 61, Col: 19): The expression is not closed` because line 61 is an unquoted YAML scalar truncated at ` #{0}` (`yaml.safe_load` returns `"${{ github.event_name == 'workflow_dispatch' && format('Implement issue"`).
- Verified `anthropics/claude-code-action@1f291e1cfe0f5fc21db2aef19af844591600ade7` (`src/github/validation/actor.ts` and `permissions.ts`): bot actor `github-actions[bot]` passes `checkHumanActor` when `allowed_bots` includes `github-actions[bot]` and passes `checkWritePermissions` via `actor.endsWith("[bot]")`.
- Unblocks live firing verification in ariaxhan/kernel-claude#295, which cannot execute in a single confined attempt because the trusted runner only publishes commits after `done=true` while live dispatch requires the fixed workflow on origin/main first.

### Who can do it
lane

### Needs GUI session
no - headless shell and local repo tests only

### Deadline
2026-12-13T10:00:00-08:00

