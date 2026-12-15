## Problem

kernel-claude has no enforcement of git workflow per project profile. We just built profile detection (#54) and immediately bypassed it — committing and pushing directly without PR or review. The workflow docs say "optional PR" and "when possible." That's not a process, it's a suggestion.

## Design: Modern Trunk-Based, Profile-Gated

| Step | `local` | `github` | `github-oss` | `github-production` |
|------|---------|----------|--------------|---------------------|
| Branch | optional | feature/{name} tier 2+ | feature/{name} ALWAYS | feature/{name} ALWAYS |
| PR | no | no | REQUIRED | REQUIRED |
| Review | no | self (/kernel:review) | /kernel:review + Copilot | /kernel:review + human approval |
| Merge target | main | main | main (protected) | main (protected + environments) |
| Rulesets | none | none | required checks | required checks + CODEOWNERS + approvals |
| Version bump | no | manual | via PR | on merge to main |

All profiles use trunk-based development: `feature → PR → main`. No dev/staging branch. GitHub Environments + rulesets handle deployment gates.

## Files to Change

1. `skills/git/SKILL.md` — Replace loose branch_strategy with profile-gated workflow matrix
2. `workflows/feature.md` — Step 6 (Ship): profile-aware PR creation, not "optional"
3. `workflows/bugfix.md` — Same treatment as feature
4. `workflows/refactor.md` — Same treatment as refactor
5. `hooks/scripts/session-start.sh` — Add git workflow rules to profile-gated context output
6. `rules/kernel.md` — Add invariant: github-oss and github-production MUST create PR before merge

## Enforcement Points

1. **session-start.sh** tells the agent what workflow to follow (context injection)
2. **workflows/*.md** define the process agents follow
3. **rules/kernel.md** makes PR-before-merge an invariant for oss/production
4. **GitHub Rulesets** (manual setup) block direct push to main

## Done When

- [ ] Git skill has profile-gated workflow matrix
- [ ] All 3 workflow files enforce PR for github-oss and github-production
- [ ] session-start.sh injects git workflow rules based on profile
- [ ] kernel.md invariant blocks direct-to-main for oss/production
- [ ] Tests verify workflow selection per profile
- [ ] #54 (feature/project-profile) is merged via the new process (eat our own dogfood)

## Relationship to Other Issues

- **Depends on #54** (profile detection) — already implemented
- **Parent #49** (GitHub as unified interface) — this defines the git layer
- **Enables #50** (Issues as contracts) — PRs link to issues
- **Complements #53** (agent personality) — reviewer agent posts with its voice