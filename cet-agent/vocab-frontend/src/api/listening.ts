// Listening module API client. Matches backend/api/listening.py — read-only.

export type Level = 'cet4' | 'cet6'
export type Section = 'news' | 'conversation' | 'passage' | 'recording' | 'lecture'
export type Speakers = 'single' | 'dual'

export interface ExamSetSummary {
  level: Level
  set_no: number
  exam_year: number
  exam_month: number
  passage_count: number
}

export interface QuestionDto {
  id: number
  q_no: number
  stem: string
  options: Record<'A' | 'B' | 'C' | 'D', string>
  answer: 'A' | 'B' | 'C' | 'D' | null
}

export interface AnalysisEntry {
  q_no: number
  correct_reason: string
  distractors: Partial<Record<'A' | 'B' | 'C' | 'D', string>>
  evidence: string  // 应为 transcript 里能子串匹配的一整句
}

export interface PassageDto {
  id: number
  level: Level
  set_no: number
  section: Section
  index_in_section: number
  speakers: Speakers
  audio_start_sec: number | null
  audio_end_sec: number | null
  tags: string[]
  transcript: string
  questions: QuestionDto[]
  is_generated?: boolean
  has_audio?: boolean  // AI 生成题专用: 后端 TTS 已产出 MP3 且文件在盘上
  audio_segments?: AudioSegmentDto[]
  analysis?: AnalysisEntry[] | null  // 每题一条结构化分析, 由 LLM 生成
  scene_hint?: string | null
  created_at?: string | null
  pool_hit?: boolean
}

export interface AudioSegmentDto {
  index: number
  text: string
  kind: 'transcript' | 'bridge' | 'question' | string
  filename: string
  url: string
}

export interface GenerateRequest {
  level: Level
  section: Section
  topic_tag?: string
  scene_hint?: string
}

export interface ExamSetDto {
  level: Level
  set_no: number
  exam_year: number
  exam_month: number
  passages: PassageDto[]
}

export interface TagAggregate {
  tag: string
  total: number
  cet4: number
  cet6: number
}

async function getJson<T>(url: string): Promise<T> {
  const res = await fetch(url, { headers: { Accept: 'application/json' } })
  if (!res.ok) throw new Error(`GET ${url} -> ${res.status}`)
  return res.json() as Promise<T>
}

export function fetchSets(): Promise<ExamSetSummary[]> {
  return getJson('/api/listening/sets')
}

export function fetchSet(level: Level, setNo: number): Promise<ExamSetDto> {
  return getJson(`/api/listening/set/${level}/${setNo}`)
}

export function fetchPassage(id: number): Promise<PassageDto> {
  return getJson(`/api/listening/passage/${id}`)
}

export function fetchTags(): Promise<TagAggregate[]> {
  return getJson('/api/listening/tags')
}

export function audioUrl(passageId: number, source: "exam" | "ai" = "exam"): string {
  return `/api/listening/audio/${passageId}?source=${source}`
}

export function fetchGenerated(params: {
  level?: Level; section?: Section; tag?: string; limit?: number
} = {}): Promise<PassageDto[]> {
  const qs = new URLSearchParams()
  if (params.level) qs.set('level', params.level)
  if (params.section) qs.set('section', params.section)
  if (params.tag) qs.set('tag', params.tag)
  if (params.limit) qs.set('limit', String(params.limit))
  const suffix = qs.toString() ? `?${qs.toString()}` : ''
  return getJson(`/api/listening/generated${suffix}`)
}

export async function generateListening(req: GenerateRequest): Promise<PassageDto> {
  const res = await fetch('/api/listening/generated', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(req),
  })
  if (!res.ok) {
    let detail = `${res.status}`
    try {
      const err = await res.json()
      if (err?.detail) detail = err.detail
    } catch { /* body not JSON */ }
    throw new Error(detail)
  }
  return res.json() as Promise<PassageDto>
}

export async function deleteGenerated(id: number): Promise<void> {
  const res = await fetch(`/api/listening/generated/${id}`, { method: 'DELETE' })
  if (!res.ok) throw new Error(`DELETE ${id} -> ${res.status}`)
}

/** (Re)synthesize MiniMax audio for a generated passage. First-time generation
 * runs automatically in POST /generated; this endpoint is for retry when TTS
 * failed or when the user wants a fresh random voice pick. */
export async function regenerateAudio(id: number): Promise<PassageDto> {
  const res = await fetch(`/api/listening/generated/${id}/audio`, { method: 'POST' })
  if (!res.ok) {
    let detail = `${res.status}`
    try {
      const err = await res.json()
      if (err?.detail) detail = err.detail
    } catch { /* body not JSON */ }
    throw new Error(detail)
  }
  return res.json() as Promise<PassageDto>
}

/** (Re)generate the per-question analysis. Called automatically after passage
 * generation; this endpoint retries if that step failed or user wants a fresh cut. */
export async function regenerateAnalysis(id: number): Promise<PassageDto> {
  const res = await fetch(`/api/listening/generated/${id}/analysis`, { method: 'POST' })
  if (!res.ok) {
    let detail = `${res.status}`
    try {
      const err = await res.json()
      if (err?.detail) detail = err.detail
    } catch { /* body not JSON */ }
    throw new Error(detail)
  }
  return res.json() as Promise<PassageDto>
}

export type TutorChatRole = 'user' | 'assistant'
export interface TutorChatMessage {
  role: TutorChatRole
  content: string
}
export type TutorChatEvent =
  | { type: 'text'; delta: string }
  | { type: 'done' }
  | { type: 'error'; message: string }

/** SSE follow-up chat. LLM has full passage + questions + answers + analysis
 * as context; frontend just sends user message + history. */
export function streamTutorChat(
  passageId: number,
  message: string,
  history: TutorChatMessage[],
): AsyncGenerator<TutorChatEvent> {
  return (async function* () {
    const r = await fetch(`/api/listening/generated/${passageId}/analysis/chat`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Accept: 'text/event-stream' },
      body: JSON.stringify({ message, history }),
    })
    if (!r.ok) throw new Error(`tutor-chat ${r.status}: ${await r.text()}`)
    if (!r.body) throw new Error('tutor-chat: no response body')
    const reader = r.body.getReader()
    const decoder = new TextDecoder('utf-8')
    let buf = ''
    try {
      while (true) {
        const { value, done } = await reader.read()
        if (done) break
        buf += decoder.decode(value, { stream: true })
        buf = buf.replace(/\r\n/g, '\n')
        let idx: number
        while ((idx = buf.indexOf('\n\n')) >= 0) {
          const block = buf.slice(0, idx)
          buf = buf.slice(idx + 2)
          let evType = 'text'
          let dataStr = ''
          for (const line of block.split('\n')) {
            if (line.startsWith('event:')) evType = line.slice(6).trim()
            else if (line.startsWith('data:')) dataStr += line.slice(5).trim()
          }
          if (!dataStr) continue
          try {
            const payload = JSON.parse(dataStr) as Record<string, unknown>
            yield { type: evType, ...payload } as TutorChatEvent
          } catch (e) {
            console.warn('tutor-chat SSE parse fail', dataStr, e)
          }
        }
      }
    } finally {
      reader.releaseLock()
    }
  })()
}

// Keep in sync with backend/listening/tag_pipeline.py::TAG_VOCAB.
export const LISTENING_TAG_VOCAB: string[] = [
  '教育', '科技', '环保', '经济',
  '健康', '职场', '文化', '社会',
  '动物', '饮食', '心理', '旅行',
  '艺术', '体育', '家庭', '法律',
  '科研', '时政', '交通', '居住',
  '商业', '历史',
]

// Section rendering helpers — kept here so multiple views stay consistent.
export const SECTION_LABEL: Record<Section, string> = {
  news: '短新闻',
  conversation: '长对话',
  passage: '篇章',
  recording: '讲座/讲话',
  lecture: '讲座',
}

export const SECTION_ICON: Record<Section, string> = {
  news: '📰',
  conversation: '💬',
  passage: '📖',
  recording: '🎧',
  lecture: '🎓',
}
