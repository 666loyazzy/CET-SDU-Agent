import { cet4Rewrites } from './cet4'
import { cet6Rewrites } from './cet6'
import type { RewriteSet, WritingLevel } from './item'

export type { RewriteDifficulty, RewriteExercise, WritingLevel } from './item'

export const writingRewrites: Record<WritingLevel, RewriteSet> = {
  'CET-4': cet4Rewrites,
  'CET-6': cet6Rewrites,
}
