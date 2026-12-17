import type { Book } from '@/composables/vocabSession'

export const phraseCategories = {
  usage: '固定搭配',
  writing: '作文句式',
  daily: '日常交流',
} as const

export type PhraseScope = keyof typeof phraseCategories | 'all'
export type PhraseAction = 'start' | 'next' | 'previous' | 'check' | 'reveal'
export interface PhraseQuestion {
  id: string
  category: Exclude<PhraseScope, 'all'>
  chinese: string
  context: string
  word_count: number
  reason: 'new' | 'retry' | 'due'
  answers: string[]
  matches: boolean[]
  complete: boolean
  checked: boolean
  assisted: boolean
  reference: string | null
}

export interface PhrasePracticeState {
  book: Book
  revision: number
  scope: PhraseScope
  question: PhraseQuestion | null
  can_go_back: boolean
  new_count: number
  due_count: number
  retry_count: number
  stable_count: number
  next_due_at: number | null
}

export async function runPhraseExercise(
  action: PhraseAction, book: Book, previous: PhrasePracticeState | null, signal: AbortSignal, scope?: PhraseScope, answers?: string[],
): Promise<PhrasePracticeState> {
  const fallback = '连接短语练习服务失败，请重试。'
  const response = await fetch('/api/phrase-practice/exercise', {
    method: 'POST', signal, credentials: 'same-origin', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ action, book, scope, revision: previous?.revision, attempt_id: previous?.question?.id, answers }),
  }).catch(() => { throw new Error(fallback) })
  if (!response.ok) {
    const payload = await response.json().catch(() => ({}))
    throw new Error(typeof payload?.detail === 'string' ? payload.detail : fallback)
  }
  return response.json().catch(() => { throw new Error(fallback) })
}
