import type { DiagnoseExercise } from '@/types/exercises';
import type { DiagnoseAnswer, GradeResult } from '@/types/grading';

export function gradeDiagnose(exercise: DiagnoseExercise, answer: DiagnoseAnswer): GradeResult {
  const correct = answer.selectedOptionId === exercise.correctOptionId;
  return {
    correct,
    correctAnswer: exercise.correctOptionId,
    explanation: exercise.explanation,
    conceptUpdates: exercise.concepts.map((conceptId) => ({
      conceptId,
      delta: correct ? 10 : -5,
    })),
  };
}
