import type {
  PronunciationEntry,
  WordMemory,
  WordPractice,
  WordResult
} from '@/api/wordPronunciation'
export const entry = (en = 'present'): PronunciationEntry => ({
  en,
  zh: en === 'present' ? '礼物；现在' : '世界',
  ipa: '/ˈprezənt/',
  phones: ['P', 'R', 'EH1'],
  category: 'word',
  reference_available: true,
  reference_url: `/api/pronunciation/word-references/${en}`,
  phoneme_tips: [{ phone: 'EH1', ipa: 'e', stress: 1, tip: '短促自然地发音。' }]
})
export const memory: WordMemory = {
  enabled: true,
  goal: '',
  facts: [],
  patterns: [],
  review_words: []
}
export const result = (): WordResult => ({
  duration_s: 1.2,
  quality: {},
  chart: {
    time_s: [0, 0.3, 0.6, 1.2],
    semitones: [0, 2, null, 1],
    energy_dbfs: [-20, -15, -24, -30],
    waveform: [
      [0, -0.2, 0.2],
      [0.3, -0.4, 0.3]
    ]
  },
  reference: {
    result: { duration_s: 0.6, chart: { time_s: [0, 0.15, 0.3, 0.6], semitones: [1, 3, null, 2] } }
  },
  phonemes: [
    {
      phone: 'EH1',
      ipa: 'e',
      start_s: 0.2,
      end_s: 0.5,
      reference_start_s: 0.1,
      reference_end_s: 0.25,
      duration_ratio: 2,
      spectral_distance: 0.42,
      status: 'adjust'
    }
  ],
  score: {
    version: 'test-1',
    total: 74,
    status: 'scored',
    label: '单词跟读分',
    comparison_key: 'same-word',
    components: [
      { code: 'duration', label: '整体时长', value: 70, weight: 0.4, detail: '时长比 1.2。' },
      { code: 'pitch', label: '音高走势', value: 80, weight: 0.3, detail: '音高变化对照。' },
      { code: 'spectral', label: '音色距离', value: 72, weight: 0.3, detail: '片段音色对照。' }
    ]
  },
  findings: [
    {
      id: 'f1',
      code: 'duration',
      label: '缩短元音',
      evidence: '这一段时长 0.3 秒。',
      action: '听示范，短促读出元音。',
      start_s: 0.2,
      end_s: 0.5,
      priority: 50
    }
  ],
  trace: [],
  coaching: {
    summary: '先练短元音。',
    evidence_ids: ['f1'],
    steps: ['听示范。', '连回整个单词。'],
    source: 'local'
  },
  comparison: { previous_id: 'old', previous_score: 70, change: 4 }
})
export const practice = (overrides: Partial<WordPractice> = {}): WordPractice => ({
  id: 'p1',
  word: 'present',
  book: 'cet4',
  created_at: 1793808000,
  status: 'completed',
  audio_url: '/api/pronunciation/word-practices/p1/audio',
  result: result(),
  ...overrides
})
export function deferred<T>() {
  let resolve!: (value: T) => void
  let reject!: (error: Error) => void
  const promise = new Promise<T>((yes, no) => {
    resolve = yes
    reject = no
  })
  return { promise, resolve, reject }
}
