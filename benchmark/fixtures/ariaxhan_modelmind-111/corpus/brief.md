## Summary

Add the `diagnose` exercise type to the discriminated union. Users are presented with a flawed AI/LLM output or interaction and must identify the root cause (e.g., hallucination from missing context, prompt injection, tokenization artifact). Teaches diagnostic reasoning about model behavior.

## Files to change

1. **Type definition** — `src/types/exercises.ts`: Add `DiagnoseExercise` to the discriminated union
2. **Grading function** — `src/domain/grading/`: Add `gradeDiagnose.ts` with pure grading logic
3. **Component** — `src/components/exercises/`: Add `DiagnoseExercise.tsx` renderer
4. **Dispatchers** — Update `ExerciseRenderer` and `gradeExercise` index to handle the new `diagnose` case
5. **Tests** — `__tests__/domain/grading/`: Add `gradeDiagnose.test.ts` (test-first, before implementation)

## Notes

The exercise type system uses a discriminated union in `src/types/exercises.ts`. The compiler enforces exhaustiveness — adding a new variant without handling all switch cases produces a type error. Follow the existing pattern (7 current types: multiple_choice, sort, sequence, match, triage, comparison, decision_tree).