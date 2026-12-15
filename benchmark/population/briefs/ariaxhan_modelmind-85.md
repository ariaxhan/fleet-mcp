## What

Invite code section currently only has Share button. Add a "Copy" button that copies code to clipboard with confirmation toast.

## Implementation
- `Clipboard.setStringAsync(inviteCode)` (expo-clipboard)
- Brief toast: "Copied!"
- Place Copy button alongside existing Share button

## Files
- `app/friends.tsx`
- May need `npx expo install expo-clipboard`

## Test Cases
- [ ] Copy button copies invite code to clipboard
- [ ] Toast confirms copy
- [ ] Share button still works

Part of #64