Governing commission: _meta/commissions/active/2026-08-07-merge-train-to-testflight.md
Blind-review evidence: _meta/reports/blind-review-2026-08-07/ (four reviewers, four REQUEST CHANGES)

Order of work:
- [ ] #19 gates fail closed + correct base ref (PR #11)
- [ ] #21 forbidden session log out of PR #18
- [ ] #20 Promise.try / Node 22 green at head + shipped-bundle check (PR #18)
- [ ] #22 transient network vs permanent noFullText (PR #18, shared wrapper)
- [ ] #23 two-column PDF garbling (PR #18)
- [ ] #24 entity-topic round-trip (PR #12)
- [ ] #25 manual-map disclose-or-hold decision (PR #12)
- [ ] #26 P0 e2e journeys in CI WebKit
- [ ] Merge train: #11 → retarget #12 → #18, main green after each
- [ ] fastlane build → TestFlight, Aria's on-device approval (exit condition; App Store submission NOT in scope)

Minors to fix in passing: ASC Key ID hardcoded in release-readiness.sh; multi-value CURRENT_PROJECT_VERSION parse; dead living-lab.mjs CI steps; block-local-browsers hook too narrow/broad; npm audit 3 high + 1 critical triage.

Workflow note: this revives the kernel-claude github_layer (tier 2+ contracts as labeled issues; verdicts as issue comments; AgentDB first, GitHub after).