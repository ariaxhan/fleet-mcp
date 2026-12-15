import React from 'react';
import { View } from 'react-native';
import type { DiagnoseExercise as DiagnoseExerciseData } from '@/types/exercises';
import type { DiagnoseAnswer } from '@/types/grading';
import { useColors, useTypography } from '@/theme/ThemeContext';
import { spacing } from '@/theme/spacing';
import { FormattedText } from '@/components/common/FormattedText';
import { MultipleChoice } from './MultipleChoice';

type Props = {
  exercise: DiagnoseExerciseData;
  onAnswer: (answer: DiagnoseAnswer) => void;
  disabled?: boolean;
  revealResult?: boolean;
};

export const DiagnoseExercise: React.FC<Props> = ({ exercise, onAnswer, disabled, revealResult }) => {
  const colors = useColors();
  const typography = useTypography();

  return (
    <View style={{ gap: spacing.space6 }}>
      <FormattedText style={{ ...typography.body, color: colors.ink }}>
        {exercise.scenario}
      </FormattedText>
      <MultipleChoice
        key={exercise.id}
        exercise={{ ...exercise, type: 'multiple_choice' }}
        onAnswer={({ selectedOptionId }) => onAnswer({ type: 'diagnose', selectedOptionId })}
        disabled={disabled}
        revealResult={revealResult}
      />
    </View>
  );
};
