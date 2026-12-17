
import type { AnalysisEntry, Level } from './listening'
export type Source = 'exam' | 'ai'
export type Letter = 'A' | 'B' | 'C' | 'D'
export interface Attempt {
  revealed?: boolean; coach_available?: boolean
  id: string; source: Source; passage_id: number; created_at: string
  correct: number; graded: number; total: number; score: number | null
  script_viewed: boolean; analysis: AnalysisEntry[] | null
  questions: { q_no: number; user_answer: Letter; answer: Letter | null; is_correct: boolean | null }[]
}
export interface Submission {
  id: string; source: Source; passage_id: number; answers: Record<number, Letter>
  duration_ms: number; play_count: number; pause_count: number; replay_count: number
  speech_rate: number; script_viewed: boolean
}
export interface SavedWord {
  id: number; word: string; meaning: string; sentence: string
  level: Level; stage: number; next_due_at: string; word_id: number | null
}
export async function practiceRequest<T>(path: string, data?: unknown): Promise<T> {
  const response = await fetch('/api/listening/' + path, data === undefined ? {} : {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data),
  })
  if (!response.ok) {
    const error = await response.json().catch(() => null)
    throw new Error(typeof error?.detail === 'string' ? error.detail : '操作失败，请稍后重试')
  }
  return response.json()
}
export const submitAttempt = (data: Submission) => practiceRequest<Attempt>('attempts', data)
export const attemptHistory = (source: Source, id: number) =>
  practiceRequest<Attempt[]>('attempts?source=' + source + '&passage_id=' + id)

export interface CoachState {
  attempt_id: string; version: number
  stage: 'offered' | 'audio_retry' | 'text_retry' | 'completed' | 'training' | 'transfer' | 'done'
  question: { q_no: number; stem: string; options: Record<Letter, string> }
  cause: string | null; label: string; observation: string; revealed: boolean
  trace: { action: string; outcome: string }[]; unknown_words: string[]
  transcript: string | null; audio_url: string; audio_start: number | null; audio_end: number | null
  focus: string | null
  task: { transcript: string; stem: string; options: Record<Letter, string>; display_text: boolean } | null
  training_result: CoachTaskResult | null; transfer_result: CoachTaskResult | null
}
export interface CoachTaskResult {
  answer: Letter; user_answer: Letter; is_correct: boolean; explanation: string
  evidence: string; transcript: string; script_viewed: boolean; play_count: number
}
export const fetchCoach = (id: string) => practiceRequest<CoachState>('attempts/' + id + '/coach')
export const revealAttempt = (id: string) => practiceRequest<Attempt>('attempts/' + id + '/reveal', {})
export const coachStep = (id: string, data: unknown) => practiceRequest<CoachState>('attempts/' + id + '/coach/step', data)
export const coachTraining = (id: string, version: number) =>
  practiceRequest<CoachState>('attempts/' + id + '/coach/training', { version })

export interface EvidenceSpan {
  sentence_id: number; start: number; end: number; text: string
  audio: { kind: 'speech' } | { kind: 'clip'; index: number; url: string }
}
export interface QuestionEvidence {
  q_no: number; reason: string; origin: 'existing_analysis' | 'generated'; spans: EvidenceSpan[]
}
export const locateQuestionEvidence = (attemptId: string, qNo: number) =>
  practiceRequest<QuestionEvidence>('attempts/' + attemptId + '/questions/' + qNo + '/evidence', {})
