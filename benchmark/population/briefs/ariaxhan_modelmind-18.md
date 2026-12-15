## Description
Settings screen shows a "Mastery Plus" subscription card with a chevron suggesting it's tappable, but it has no onPress handler. Phase C will implement subscription, but until then this is misleading.

## Fix
Either hide the subscription card until Phase C is merged, or add a placeholder tap that says "Coming soon".

## Scope
- Tier: 1
- Files: app/(tabs)/settings.tsx