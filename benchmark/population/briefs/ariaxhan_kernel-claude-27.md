## Bug

\`CLAUDE.md\` line 1: \`<kernel version=\"7.0.4\">\`
\`plugin.json\`: \`7.1.1\`
\`marketplace.json\`: \`7.1.1\`
\`CHANGELOG.md\`: \`7.1.1\`

## Fix

Update CLAUDE.md line 1 to match.

Also: bump to 7.2.0 given the significant changes in this session (SQL injection fixes, CI gates, 26 new tests, 4 new features, 3 workflow definitions).

Update all 4 files to 7.2.0. Add CHANGELOG entry.

## Done when

- [ ] All version strings match
- [ ] CHANGELOG.md documents 7.2.0 changes