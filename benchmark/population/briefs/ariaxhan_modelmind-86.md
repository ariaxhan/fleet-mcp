## What

After courses replace units (#69), add a course dropdown/filter to ConceptPicker so users can review concepts from a specific course.

## Implementation

ConceptPicker currently shows all concepts sorted by strength. Add optional filter:
- Dropdown at top: "All concepts" / course names
- Filter concept list by selected course's concept IDs
- Default: "All concepts" (current behavior preserved)

## Dependencies
- #69 (course schema must exist — concepts tied to courses)
- #67 (migrated content — concepts mapped to courses)

## Files
- `src/components/practice/ConceptPicker.tsx`
- `app/(tabs)/practice.tsx` (pass course data)

## Test Cases
- [ ] Default "All concepts" shows all (unchanged behavior)
- [ ] Selecting a course filters to only that course's concepts
- [ ] Strength bars and sorting work within filtered view

Part of #64