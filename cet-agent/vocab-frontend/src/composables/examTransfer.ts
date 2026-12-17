import type { ExamLevel, TranslationFeedback } from '@/api/timedExam'

// One navigation only. Never put a learner's submitted text in the URL.
type Transfer = {
  mode: 'translation' | 'writing'
  level: ExamLevel
  prompt: string
  answer: string
  feedback?: TranslationFeedback
  at: number
}
let pending: Transfer | undefined
export function sendSubmission(entry: Transfer) { pending = entry }
export function takeSubmission(mode: Transfer['mode'], level: ExamLevel) {
  const entry = pending
  pending = undefined
  if (entry?.level === level && entry.mode === mode) return entry
}
