export type AssessmentBook = 'cet4' | 'cet6'
export interface VocabularyEstimate { value: number; lower: number; upper: number; confidence: number }
export interface AssessmentDomain { label: string; size: number; catalog_total: number; excluded: number }
export interface VocabularyAssessment {
  id: string
  book: AssessmentBook
  status: 'in_progress' | 'completed'
  progress: { answered: number; total: number; max_questions: number; sample_answered: number; sample_size: number; phase: 'sample' | 'confirmation' | 'completed' }
  question: { id: string; prompt: string; direction: string; options: { id: string; text: string }[]; allow_unknown: boolean } | null
  result: { estimate: VocabularyEstimate; domain: AssessmentDomain; sample_size: number; correct: number; unknown: number; confirmation_count: number; verified_words: string[]; memory_synced: boolean; method: { description: string; interval: string } } | null
}
export interface VocabularyMemory {
  enabled: boolean; skip_verified: boolean; verified_count: number
  verified_words: { en: string }[]
  latest_estimate: { estimate: VocabularyEstimate; domain: AssessmentDomain; completed_at: number } | null
}
async function request<T>(path: string, body?: unknown, method = 'POST'): Promise<T> {
  const response = await fetch(`/api/vocab-assessment${path}`, body === undefined ? undefined : {
    method, headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
  })
  if (!response.ok) {
    const data = await response.json().catch(() => ({}))
    throw new Error(typeof data.detail === 'string' ? data.detail : '快测暂时无法连接，请稍后重试。')
  }
  return response.json()
}
export const getLatestAssessment = (book: AssessmentBook) => request<{ assessment: VocabularyAssessment | null; memory: VocabularyMemory }>(`/latest?book=${book}`)
export const startAssessment = (book: AssessmentBook, requestId: string) => request<VocabularyAssessment>('/start', { book, request_id: requestId })
export const answerAssessment = (id: string, questionId: string, optionId: string | null) => request<VocabularyAssessment>(`/${encodeURIComponent(id)}/answer`, { question_id: questionId, option_id: optionId })
export const updateAssessmentMemory = (book: AssessmentBook, body: { enabled?: boolean; skip_verified?: boolean; clear?: boolean }) => request<VocabularyMemory>(`/memory?book=${book}`, body, 'PATCH')
