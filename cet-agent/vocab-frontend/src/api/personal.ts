import type { Book } from '@/composables/vocabSession'

export type Level = Book
export interface Fact {
  id: string
  module: string
  at: string
  level: string
  title: string
  detail: string
  kind: 'first' | 'repeat' | 'assisted' | 'unknown' | 'activity' | 'training' | 'retest' | 'assessment'
  source?: string | null
  scene?: string | null
  correct?: number | null
  total?: number | null
  duration_ms?: number | null
  reason?: string | null
  path?: string | null
  skills?: string[] | null
  signals?: string[] | null
}

export interface Settings {
  target_level: Level
  target_score: number | null
  exam_date: string | null
  daily_minutes: number
  feedback_style: 'concise' | 'detailed'
  interests: string
  focus: string[]
  personalized: boolean
  ai_memory: boolean
  tracking: boolean
}
export interface SettingsEnvelope {
  version: number
  source: 'default' | 'user'
  settings: Settings
  updated_at: string | null
}

export interface Task {
  plan?: string[]
  id: string
  module: string
  title: string
  detail: string
  reason: string
  minutes: number
  skill: string
  path: string
  check: string
  evidence_ids: string[]
  evidence?: Fact[]
  kind: 'resume' | 'review' | 'retest' | 'train' | 'baseline' | 'explore'
}

export interface Metric {
  translation?: {
    tree?: {finished:number; own:number; hints:number; routes:number[]; checks:number; issues:number; comparisons:number; improved:number}
    counts: {mode:string; label:string; submitted:number; independent:number; assessed:number}[]
    groups: {label:string; samples:number; mean:number; dimensions:{label:string; mean:number; max:number}[]}[]
    issues: {label:string; count:number; topics:number}[]
    mode:string
    focus:string|null
    assessed:number
    submitted:number
  }
  id: string
  module: string
  label: string
  status: 'unknown' | 'limited' | 'observed' | 'practice'
  value: string
  correct: number | null
  total: number
  materials: number
  rate: number | null
  delta_pp: number | null
  detail: string
  suggestion: string
  scope: string
}

export interface Follow {
  id: string
  title: string
  module: string
  due_on: string
  status: 'waiting' | 'due' | 'verified' | 'expired'
  detail: string
  result?: string | null
}

export interface Memory {
  id: string
  module: string
  text: string
  source: string
  at: string
}

export interface Overview {
  level: Level
  days: number
  as_of: string
  study_day: string
  minutes: number
  settings: SettingsEnvelope
  recommendation: Task | null
  alternatives: Task[]
  metrics: Metric[]
  recent: Fact[]
  summary: {
    active_days: number
    practice_count: number
    active_minutes: number | null
    due_words: number
    retests_due: number
  }
  followups: Follow[]
  memories: Memory[]
  plan: string[]
  policy_version: string
  warnings: string[]
}
export interface Plan {
  text: string
  used_ai: boolean
  source: string
}
export interface SessionOptions {
  minutes?: number
  audio: boolean
  mic: boolean
}
export interface TimelineQuery {
  days: number
  offset: number
  limit: number
  kind?: string
  module?: string
  source?: string
}
export interface FactPage { items: Fact[]; total: number }
export interface Evidence extends FactPage { metric: Metric }
export type Feedback = 'skip' | 'not_now' | 'dislike' | 'seen'

function query(fields: Record<string, string | number | boolean | undefined>) {
  const params = new URLSearchParams()
  for (const [key, value] of Object.entries(fields)) {
    if (value != null && value !== '') params.set(key, String(value))
  }
  return '?' + params.toString()
}

async function request<T>(path: string, method = 'GET', body?: unknown, signal?: AbortSignal): Promise<T> {
  const response = await fetch('/api/' + path, {
    method, signal, cache: 'no-store',
    ...(body === undefined ? {} : { headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) })
  })
  if (!response.ok) {
    if (response.status === 409) throw new Error('信息已更新，请刷新后重试。')
    if (response.status === 422) throw new Error('请检查填写的范围和格式后重试。')
    throw new Error('暂时无法完成操作，请稍后重试。')
  }
  if (response.status === 204) return undefined as T
  return response.json()
}

export const personal = {
  async overview(level: Level, days: number, options: SessionOptions, signal?: AbortSignal) {
    const data = await request<Overview>('progress/overview' + query({ level, days, ...options }), 'GET', undefined, signal)
    if (data.level !== level || !data.settings?.settings || !data.summary || !Array.isArray(data.metrics)) {
      throw new Error('学习记录暂不可用，请稍后刷新。')
    }
    return data
  },
  timeline(level: Level, filters: TimelineQuery, signal?: AbortSignal) {
    return request<FactPage>('progress/timeline' + query({ level, ...filters }), 'GET', undefined, signal)
  },
  evidence(level: Level, days: number, metric: string, signal?: AbortSignal, offset=0) {
    return request<Evidence>('progress/evidence' + query({ level, days, metric, offset, limit:20 }), 'GET', undefined, signal)
  },
  settings() { return request<SettingsEnvelope>('profile/settings') },
  update(settings: Settings, version: number) {
    return request<SettingsEnvelope>('profile/settings', 'PUT', { ...settings, version })
  },
  dismiss(level: Level, id: string) {
    return request<unknown>('progress/memories/dismiss', 'POST', { level, id })
  },
  erase(level: Level) {
    return request<unknown>('progress/trail' + query({ level }), 'DELETE')
  },
  feedback(level: Level, id: string, action: Feedback) {
    return request<unknown>('progress/recommendations/feedback', 'POST', { level, id, action })
  },
  plan(level: Level, options: SessionOptions, signal?: AbortSignal) {
    return request<Plan>('progress/plan' + query({ level, ...options }), 'POST', undefined, signal)
  },
}
