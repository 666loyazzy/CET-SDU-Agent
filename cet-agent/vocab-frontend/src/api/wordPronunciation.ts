export type WordBook = 'cet4' | 'cet6'
export type WordStatus = 'queued' | 'processing' | 'completed' | 'failed'
export interface WordTip {
  phone?: string
  ipa?: string
  stress?: number | null
  tip?: string
  text?: string
  title?: string
  action?: string
}
export interface PronunciationEntry {
  en: string
  zh: string
  ipa: string
  phones: string[]
  reference_available: boolean
  reference_url: string | null
  category: string
  tips?: (string | WordTip)[]
  teaching_tips?: (string | WordTip)[]
  phoneme_tips?: WordTip[]
}
export interface WordCatalog {
  items: PronunciationEntry[]
  total: number
  page: number
  page_size: number
  book: WordBook
}
export interface WordTrace {
  id: string
  label?: string
  status: string
  message?: string
  started_at?: number
  finished_at?: number
}
export interface WordPhoneme {
  phone: string
  ipa: string
  start_s: number | null
  end_s: number | null
  reference_start_s: number | null
  reference_end_s: number | null
  duration_ratio: number | null
  spectral_distance: number | null
  status: string
}
export interface WordScore {
  version: string
  total: number | null
  status: string
  label: string
  components: {
    code: string
    label: string
    value: number | null
    weight: number
    detail: string
  }[]
  comparison_key: string
  reason?: string
  method?: string
}
export interface WordFinding {
  id: string
  code: string
  label: string
  evidence: string
  action: string
  start_s: number | null
  end_s: number | null
  priority: number | string
}
export interface WordCoaching {
  summary: string
  evidence_ids: string[]
  steps: (string | { title?: string; instruction?: string; action?: string; text?: string })[]
  source: string
  trace?: WordTrace[]
}
export interface WordResult {
  duration_s: number
  quality: { warnings?: string[]; [key: string]: unknown }
  chart: {
    time_s?: number[]
    semitones?: (number | null)[]
    f0_hz?: (number | null)[]
    energy_dbfs?: (number | null)[]
    waveform?: number[][]
  }
  reference?: { result?: { duration_s: number; chart: WordResult['chart'] } | null }
  resynthesis?: { available: boolean; label?: string; modes?: string[] }
  phonemes: WordPhoneme[]
  score: WordScore
  findings: WordFinding[]
  trace: WordTrace[]
  coaching?: WordCoaching | null
  comparison?: { previous_id: string; previous_score: number | null; change: number | null } | null
}
export interface WordPractice {
  id: string
  word: string
  book: WordBook
  created_at: number | string
  status: WordStatus
  result?: WordResult | null
  error?: string | null
  audio_url?: string | null
  trace?: WordTrace[]
}
export interface WordMemory {
  enabled: boolean
  goal: string
  facts: (
    | string
    | {
        source_id?: string
        practice_id?: string
        en?: string
        word?: string
        book?: WordBook
        total?: number | null
        created_at?: number | string
        evidence_ids?: string[]
        summary?: string
        text?: string
      }
  )[]
  patterns:
    | Record<string, number | string>
    | { label?: string; code?: string; count?: number; summary?: string }[]
  review_words: (string | { word: string; en?: string; book?: WordBook; reason?: string })[]
}

const base = '/api/pronunciation'
async function request(path: string, init: RequestInit = {}) {
  const response = await fetch(base + path, { credentials: 'same-origin', ...init })
  if (!response.ok) {
    let message = '请求未完成，请重试。'
    try {
      const body = await response.json()
      if (typeof body.detail === 'string') message = body.detail
      else if (typeof body.error === 'string') message = body.error
    } catch {
      /* Preserve a readable error for non-JSON responses. */
    }
    throw new Error(message)
  }
  return response
}
async function json<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await request(path, init)
  return response.status === 204 ? (undefined as T) : response.json()
}
const body = (value: unknown): RequestInit => ({
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify(value)
})

export const wordPronunciationApi = {
  catalog(
    params: {
      book: WordBook
      q: string
      page: number
      page_size: number
      focus: 'all' | 'difficult'
    },
    signal?: AbortSignal
  ) {
    const query = new URLSearchParams(
      Object.entries(params).map(([key, value]) => [key, String(value)])
    )
    return json<WordCatalog>(`/words?${query}`, { signal })
  },
  word(word: string, book: WordBook, signal?: AbortSignal) {
    return json<PronunciationEntry>(`/words/${encodeURIComponent(word)}?book=${book}`, { signal })
  },
  history(word: string, book: WordBook, signal?: AbortSignal) {
    return json<{ items: WordPractice[]; total: number }>(
      `/word-practices?${new URLSearchParams({ word, book })}`,
      { signal }
    )
  },
  submit(file: Blob, filename: string, word: string, book: WordBook, signal?: AbortSignal) {
    const form = new FormData()
    form.append('file', file, filename)
    form.append('word', word)
    form.append('book', book)
    form.append('read_confirmed', 'true')
    return json<{ id: string; status: WordStatus }>('/word-analyses', {
      method: 'POST',
      body: form,
      signal
    })
  },
  practice(id: string, signal?: AbortSignal) {
    return json<WordPractice>(`/word-practices/${encodeURIComponent(id)}`, { signal })
  },
  remove(id: string, signal?: AbortSignal) {
    return json<void>(`/word-practices/${encodeURIComponent(id)}`, { method: 'DELETE', signal })
  },
  memory(signal?: AbortSignal, book?: WordBook) {
    return json<WordMemory>(book ? '/word-memory?book=' + book : '/word-memory', { signal })
  },
  updateMemory(value: { enabled?: boolean; goal?: string; clear?: boolean }, signal?: AbortSignal, book?: WordBook) {
    return json<WordMemory>(book ? '/word-memory?book=' + book : '/word-memory', { method: 'PUT', ...body(value), signal })
  },
  coach(id: string, question: string, signal?: AbortSignal) {
    return json<WordCoaching>(`/word-practices/${encodeURIComponent(id)}/coach`, {
      method: 'POST',
      ...body({ question }),
      signal
    })
  },
  async resynthesize(id: string, signal?: AbortSignal) {
    const response = await request(`/word-practices/${encodeURIComponent(id)}/resynthesis`, {
      method: 'POST',
      signal
    })
    const audio = await response.blob()
    if (!audio.size || !/^(audio\/|application\/octet-stream)/i.test(audio.type))
      throw new Error('示范音频未生成，请重试。')
    return audio
  }
}

export function wordTraceLabel(step: WordTrace): string {
  const labels: Record<string, string> = {
    'word.validate': '确认练习单词',
    'reference.decode': '读取标准示范',
    'reference.quality': '检查示范音频',
    'word.compare': '对照单词发音',
    'coach.evidence': '整理本次发音依据',
    'audio.decode': '读取录音',
    'audio.quality': '检查录音质量',
    'praat.extract': '测量音高与音量',
    'text.align': '定位单词与音素',
    'phoneme.align': '定位音素',
    'phoneme.compare': '对照音素',
    'word.assess': '汇总跟读分',
    'word.score': '计算跟读分',
    'reference.compare': '对比标准示范',
    'chart.validate': '整理分析图表',
    'memory.update': '保存练习记录',
    'coach.context': '回顾本次录音',
    'coach.generate': '整理练习建议',
    'coach.validate': '核对建议',
    'coach.save': '保存建议'
  }
  return step.label || labels[step.id] || '处理录音'
}
