Aria 2026-08-27 morning: group the desk list in the sidebar by repo owner, and allow dragging to reorder / pinning.

Pinned desks sit above the owner groups, in the order she dragged them. Unpinned desks are grouped by the owner half of repo (ariaxhan, then other orgs), owners A-Z, desks A-Z inside a group unless she pinned them. Put-away stays in the drawer, ungrouped, as today. A gate is never hidden by grouping or pin.

Persist pin order next to hidden.json (same state dir, atomic write). Demo fixture gets at least two owners and one pinned desk so shoot.sh shows it. Unit-test the ordering in StateRules or Store, no app host.

Post landing here. Do not start M5.