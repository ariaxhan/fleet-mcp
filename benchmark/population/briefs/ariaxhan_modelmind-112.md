## Summary

Add the `spot_the_flaw` exercise type to the discriminated union. Users are shown an AI/LLM output that contains a subtle error and must identify exactly what is wrong and why (e.g., confident but factually incorrect claim, logical inconsistency, misattributed source). Trains critical evaluation of model outputs.

## Files to change

1. **Type definition** — `src/types/exercises.ts`: Add `SpotTheFlawExercise` to the discriminated union
2. **Grading function** — `src/domain/grading/`: Add `gradeSpotTheFlaw.ts` with pure grading logic
3. **Component** — `src/components/exercises/`: Add `SpotTheFlawExercise.tsx` renderer
4. **Dispatchers** — Update `ExerciseRenderer` and `gradeExercise` index to handle the new `spot_the_flaw` case
5. **Tests** — `__tests__/domain/grading/`: Add `gradeSpotTheFlaw.test.ts` (test-first, before implementation)

## Notes

The exercise type system uses a discriminated union in `src/types/exercises.ts`. The compiler enforces exhaustiveness — adding a new variant without handling all switch cases produces a type error. Follow the existing pattern (7 current types: multiple_choice, sort, sequence, match, triage, comparison, decision_tree).