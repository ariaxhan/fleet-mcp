Owner: Nexus Office chat

Origin: grooming pass 2026-11-16. `fault-intake.py` (called from `_meta/services/vaults-doctor.sh:15`) keys its dedupe marker on the full fault message, which embeds the live disk percentage. The same disk check therefore opened five separate issues in two days: #872 (14%), #873 (15%), #874 (12%), #875 (24%), #876 (22%, from one manual `vaults doctor` run). Each is a duplicate the runner would dispatch.

## Acceptance
- [ ] Fault-intake dedupes on a stable key (job + check identity, numbers stripped), so a repeat failure of an open check comments on the existing issue instead of opening a new one
- [ ] Regression test: two disk failures with different percentages produce one open issue
- [ ] A manual `vaults doctor --quiet` run while #875 is open files no new issue (verify with `gh issue list -R ariaxhan/Vaults`)

SURFACE OF RECORD: https://github.com/ariaxhan/Vaults/issues (no new duplicate doctor issues).


