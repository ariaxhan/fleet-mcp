## Vision

kernel-claude currently loads identical context for every project type — solo scripts get the same 200-line session-start output as 50-contributor OSS repos. This wastes tokens, creates confusion, and references features (Discussions, Wiki, Pages) that don't apply.

## Profile Tiers

| Tier | Detection | Description |
|------|-----------|-------------|
| `local` | No GitHub remote | Solo projects, scripts, experiments |
| `github` | GitHub remote, private | Personal/private repos |
| `github-oss` | GitHub remote, public | Open source projects |
| `github-production` | GitHub remote + (collaborators > 2 OR environments configured OR projects board) | Team collaboration, public or private |

## Feature Matrix

| Feature | `local` | `github` | `github-oss` | `github-production` |
|---------|---------|----------|--------------|---------------------|
| AgentDB | yes | yes | yes | yes |
| Context verbosity | minimal | standard | full | full + team signals |
| Discussions | no | no | Agent Logs, Learnings, Decisions | + structured post-mortems |
| Wiki | no | no | Auto-maintained | Auto-maintained + runbooks |
| Pages dashboard | no | no | Metrics | Metrics + SLA tracking |
| Branch strategy | simple | feature branches | feature + protection | feature + environments + required reviews |
| Rulesets | no | basic | required checks | required checks + CODEOWNERS + approval gates |
| Projects board | no | no | no | Kanban: contracts → review → done |
| Issues integration | no | manual | agent contracts → issues | + templates, labels, milestones |

## Detection Signals

**Local-first (instant, offline-safe):**
- `git remote get-url origin` → contains "github.com"?
- `.github/workflows/` exists?
- `.github/copilot-instructions.md` exists?

**API-backed (cached 1hr, graceful degradation):**
- `gh api repos/{owner}/{repo} --jq '.visibility'` → public/private
- `gh api repos/{owner}/{repo} --jq '.has_discussions'`
- `gh api repos/{owner}/{repo}/collaborators --jq length` → > 2 = production signal
- `gh api repos/{owner}/{repo}/environments --jq '.total_count'` → > 0 = production signal

## Implementation

1. `detect_profile()` function in `common.sh` — returns `local|github|github-oss|github-production`
2. Cache result in `/tmp/kernel-profile-{repo-hash}` (1hr TTL)
3. `session-start.sh` uses profile to gate context output
4. Profile printed in session header: `**Profile:** github-oss`

## Relationship to Existing Issues

- **Parent of #49** (GitHub as unified interface) — profile determines WHEN #49 features activate
- **Enables #50-53** — Discussions/Wiki/Issues only for appropriate profiles
- **Independent of #43** (telemetry) — telemetry runs for all profiles
- **Complements #42** (dreamer) — dream output destination depends on profile

## Done When

- [ ] `detect_profile()` in common.sh with 4-tier detection
- [ ] Profile caching with 1hr TTL
- [ ] session-start.sh gates context by profile
- [ ] `local` profile outputs <50 lines (currently ~200)
- [ ] `github-production` profile includes team signals
- [ ] Graceful offline degradation (defaults to `local` or `github`)
- [ ] Tests for profile detection logic