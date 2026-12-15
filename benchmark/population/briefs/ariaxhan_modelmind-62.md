## Context

From [Dream: User Feedback System] — pragmatist approach. Second feedback surface for general app feedback.

## What

Add a "Send Feedback" row in Settings that opens a `UserFeedbackSheet` bottom sheet.

**Component:** `src/components/feedback/UserFeedbackSheet.tsx`
- Category picker: content issue, app bug, suggestion, other
- Text area (required, 500 char max)
- Auto-attaches metadata: appVersion, locale, device info, userId (if authenticated)
- Submit button saves via `saveFeedback()` with type 'app'
- Success confirmation toast/text

**Integration:** `app/(tabs)/settings.tsx`
- New row in "Data & Privacy" section: icon `chatbox-outline`, title "Send Feedback" / "의견 보내기"
- Opens `UserFeedbackSheet` on press

**i18n strings (~10):** `src/utils/i18n-strings.ts`
- `feedback.sendFeedback` — "Send Feedback" / "의견 보내기"
- `feedback.category` — "Category" / "카테고리"
- `feedback.category.content` — "Content issue" / "콘텐츠 문제"
- `feedback.category.bug` — "App bug" / "앱 버그"
- `feedback.category.suggestion` — "Suggestion" / "제안"
- `feedback.category.other` — "Other" / "기타"
- `feedback.yourMessage` — "Your message" / "내용을 입력하세요"
- `feedback.submit` — "Submit" / "보내기"
- `feedback.submitted` — "Feedback submitted!" / "의견이 전송되었습니다!"

## Constraints

- Uses existing `BottomSheet` component
- Theme tokens only
- Category labels culturally adapted (not literal translations)
- 48px touch targets, full accessibility labels

## Depends on

- #feedback types/storage issue

## Deferred (future issues)

- Sync feedback to D1 (add alongside existing progress sync)
- Exercise-level report flag (pill on FeedbackSheet)
- Analytics dashboard for reviewing feedback