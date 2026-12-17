export type WritingLevel = 'CET-4' | 'CET-6'
export type RewriteDifficulty = 'word' | 'phrase' | 'structure'
type Answers = readonly [string, ...string[]]

export interface RewriteTarget { before: string; original: string; after: string }

export interface RewriteExercise {
  source: string
  meaning: string
  target?: RewriteTarget
  task: string
  hint?: string
  answers: Answers
  explanation: string
}

type MarkedSentence = `${string}[${string}]${string}`

export function replace(marked: MarkedSentence, meaning: string, answers: Answers, explanation: string, hint?: string): RewriteExercise & { target: RewriteTarget } {
  const start = marked.indexOf('[')
  const end = marked.indexOf(']', start)
  const before = marked.slice(0, start)
  const original = marked.slice(start + 1, end)
  const after = marked.slice(end + 1)
  return {
    source: before + original + after, target: { before, original, after }, meaning, answers, explanation, hint,
    task: hint ? '用意思相近的词组替换标出的部分，留意主语和时态。' : '用一个意思相近的单词替换标出的词。',
  }
}

export function restructure(source: string, meaning: string, task: string, hint: string, answers: Answers, explanation: string): RewriteExercise {
  return { source, meaning, task, hint, answers, explanation }
}

export type RewriteSet = Record<RewriteDifficulty, readonly RewriteExercise[]>
