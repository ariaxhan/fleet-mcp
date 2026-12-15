import { gradeDiagnose } from '@/domain/grading/gradeDiagnose';
import { gradeExercise, formatCorrectAnswer } from '@/domain/grading';
import { validateExercise } from '@/data/schemas/validateExercise';
import type { DiagnoseExercise } from '@/types/exercises';
import type { DiagnoseAnswer } from '@/types/grading';

export const exercise: DiagnoseExercise = {
  type: 'diagnose',
  id: 'diagnose-1',
  question: 'What caused this mistake?',
  scenario: 'Asked to summarize a missing document, the LLM invents its contents.',
  explanation: 'The document was missing from the context, so the LLM guessed.',
  concepts: ['hallucination', 'context'],
  options: [
    { id: 'context', text: 'Missing context' },
    { id: 'tokens', text: 'Tokenization artifact' },
  ],
  correctOptionId: 'context',
};

const answer = (selectedOptionId: string): DiagnoseAnswer => ({ type: 'diagnose', selectedOptionId });

describe('gradeDiagnose', () => {
  it.each(['context', 'tokens', 'unknown', ''])('grades diagnosis %s', (id) => {
    const correct = id === 'context';
    expect(gradeDiagnose(exercise, answer(id))).toEqual({
      correct,
      correctAnswer: 'context',
      explanation: exercise.explanation,
      conceptUpdates: exercise.concepts.map((conceptId) => ({ conceptId, delta: correct ? 10 : -5 })),
    });
  });

  it('handles no concepts without mutating inputs', () => {
    const input = Object.freeze({ ...exercise, concepts: Object.freeze([]) });
    expect(gradeDiagnose(input, Object.freeze(answer('context'))).conceptUpdates).toEqual([]);
  });

  it('dispatches grading and formats the root cause text', () => {
    const result = gradeExercise(exercise, answer('context'));
    expect(result.correct).toBe(true);
    expect(formatCorrectAnswer(exercise, result.correctAnswer)).toBe('Missing context');
  });

  it('validates diagnosis content', () => {
    expect(validateExercise(exercise).valid).toBe(true);
    expect(validateExercise({ ...exercise, scenario: '' }).valid).toBe(false);
    expect(validateExercise({ ...exercise, correctOptionId: 'unknown' }).valid).toBe(false);
    expect(validateExercise({ ...exercise, options: [] }).valid).toBe(false);
  });
});
