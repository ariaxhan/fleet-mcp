import { gradeDiagnose } from '@/domain/grading/gradeDiagnose';
import { gradeExercise, formatCorrectAnswer } from '@/domain/grading';
import { validateExercise } from '@/data/schemas/validateExercise';
import type { DiagnoseExercise } from '@/types/exercises';

const exercise: DiagnoseExercise = {
  type: 'diagnose',
  id: 'diagnose-1',
  question: 'What caused this response?',
  scenario: 'Asked to summarize an absent document, an LLM invents a summary.',
  options: [
    { id: 'context', text: 'The document was missing from the context.' },
    { id: 'tokens', text: 'The text was split into tokens.' },
  ],
  correctOptionId: 'context',
  explanation: 'Without the document, the LLM generated unsupported details.',
  concepts: ['context', 'hallucination'],
};

describe('gradeDiagnose', () => {
  it.each(['context', 'tokens', 'unknown', ''])('grades selected cause %s', (selectedOptionId) => {
    const correct = selectedOptionId === 'context';
    expect(gradeDiagnose(exercise, { type: 'diagnose', selectedOptionId })).toEqual({
      correct,
      correctAnswer: 'context',
      explanation: exercise.explanation,
      conceptUpdates: exercise.concepts.map((conceptId) => ({ conceptId, delta: correct ? 10 : -5 })),
    });
  });

  it('supports exercises without concepts and preserves inputs', () => {
    const input = Object.freeze({ ...exercise, concepts: Object.freeze([]) });
    const answer = Object.freeze({ type: 'diagnose' as const, selectedOptionId: 'context' });
    expect(gradeDiagnose(input, answer).conceptUpdates).toEqual([]);
    expect(input).toEqual({ ...exercise, concepts: [] });
    expect(answer.selectedOptionId).toBe('context');
  });

  it('dispatches grading and formats the correct cause', () => {
    const result = gradeExercise(exercise, { type: 'diagnose', selectedOptionId: 'tokens' });
    expect(result.correct).toBe(false);
    expect(formatCorrectAnswer(exercise, result.correctAnswer)).toBe(exercise.options[0].text);
  });

  it('validates required scenario and cause choices', () => {
    expect(validateExercise(exercise).valid).toBe(true);
    for (const patch of [{ scenario: '' }, { options: [] }, { correctOptionId: 'unknown' }]) {
      expect(validateExercise({ ...exercise, ...patch }).valid).toBe(false);
    }
  });
});
