## Summary

Clean up duplicate files and move cache/state out of `.claude/` directories across NEXUS (Vaults), KERNEL (CodingVault), and SUBSTRATE (CollabVault).

## Issues Found

### Duplicates (12 files)
- **8 duplicate agents** in CollabVault/.claude/agents/ (copies of Vaults/.claude/agents/)
- **4 duplicate commands** in CollabVault/.claude/commands/ (copies of Vaults/.claude/commands/)

### Cache/State in .claude (should be in _meta/)
- `state/` (152K) - research plans, eval plans
- `logs/` (20K) - cleanup logs  
- `audit-reports/` (12K) - audit outputs

## Cleanup Plan

- [ ] Delete 8 duplicate agents from CollabVault/.claude/agents/
- [ ] Delete 4 duplicate commands from CollabVault/.claude/commands/
- [ ] Move state/ → CollabVault/_meta/research-states/
- [ ] Move logs/ → CollabVault/_meta/logs/
- [ ] Move audit-reports/ → CollabVault/_meta/audit/

## Expected Result

- `.claude/` folders contain ONLY config (agents, commands, rules, banks)
- All runtime state/logs in `_meta/` where they belong
- No duplicates between vault levels
- Clear inheritance: NEXUS → KERNEL/SUBSTRATE