import type { RewriteExercise } from '@/content/writingRewrites'
import { normalizeWord } from './normalizeWord'

export function rewrittenSentence(exercise: RewriteExercise, answer = exercise.answers[0]): string {
  const target = exercise.target
  return target ? target.before + answer + target.after : answer
}

function normalize(text: string) {
  return normalizeWord(text.replace(/。/g, '.'))
    .replace(/\bcan't\b/g, 'cannot')
    .replace(/\bwon't\b/g, 'will not')
    .replace(/\b(could|did|do|does|has|have|had|is|are|was|were|would|should|must)n't\b/g, '$1 not')
    .replace(/\s*,\s*/g, ', ')
    .replace(/\s+/g, ' ')
    .trim()
}

export type RewriteVerdict = 'matched' | 'unchanged' | 'unlisted'

export function checkRewrite(exercise: RewriteExercise, input: string): RewriteVerdict {
  const response = normalize(input)
  function matches(form: string) {
    const expected = normalize(form)
    return response === expected || response === expected.replace(/, /g, ' ')
  }
  if (matches(exercise.source) || (exercise.target && matches(exercise.target.original))) {
    return 'unchanged'
  }
  return exercise.answers.some(answer => matches(answer) || matches(rewrittenSentence(exercise, answer)))
    ? 'matched' : 'unlisted'
}
