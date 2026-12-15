## Description
3 files use hardcoded rgba overlay colors that won't work properly in dark mode:
- `settings.tsx:748`: `rgba(0,0,0,0.5)`
- `BottomSheet.tsx:98`: `rgba(26, 26, 26, 0.15)`
- `Modal.tsx:34`: `rgba(26, 26, 26, 0.4)`

## Proposed Solution
Add `overlay` and `overlayLight` tokens to both light and dark color palettes. Replace hardcoded values.

## Scope
- Tier: 1
- Files: colors.ts, darkColors.ts, 3 component files