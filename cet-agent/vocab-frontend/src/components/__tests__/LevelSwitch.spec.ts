import ProgressView from '@/views/ProgressView.vue'
import TimedExamView from '@/views/TimedExamView.vue'
import ListeningView from '@/views/ListeningView.vue'
import WordLibraryView from '@/views/WordLibraryView.vue'
import ReadingView from '@/views/ReadingView.vue'
import ChatView from '@/views/ChatView.vue'
import { createMemoryHistory, createRouter } from 'vue-router'
import WritingView from '@/views/WritingView.vue'
import { mount, flushPromises, enableAutoUnmount, type VueWrapper } from '@vue/test-utils'
import { beforeEach, afterEach, expect, it, vi } from 'vitest'
import DictationView from '@/views/DictationView.vue'

enableAutoUnmount(afterEach)
beforeEach(() => localStorage.clear())
afterEach(() => {
  vi.restoreAllMocks()
  vi.unstubAllGlobals()
})

const json = (body: unknown) => new Response(JSON.stringify(body))
function deferred<T>() {
  let resolve!: (value: T) => void
  const promise = new Promise<T>((done) => {
    resolve = done
  })
  return { resolve, promise }
}
async function switchTo(page: VueWrapper, level: 'CET-4' | 'CET-6') {
  await page
    .findAll('.cet-level-btn')
    .find((b) => b.text() === level)!
    .trigger('click')
  await flushPromises()
}

it('records a delayed dictation judgment in the original book and resumes it on return', async () => {
  const judge = deferred<Response>()
  const reviews: unknown[] = []
  localStorage.setItem('cet-agent-dictation-mode', 'zh_to_en_full')
  vi.stubGlobal('fetch', async (url: string, init?: RequestInit) => {
    if (url.includes('/lists?')) return json([{ list_no: 1 }])
    if (url.includes('/list/'))
      return json({
        words: [
          url.includes('cet4') ? { en: 'abandon', zh: '放弃' } : { en: 'compact', zh: '紧凑的' }
        ]
      })
    if (url.endsWith('/judge')) return judge.promise
    if (url.endsWith('/review/by-en')) reviews.push(JSON.parse(String(init?.body)))
    return json({})
  })
  const page = mount(DictationView)
  await flushPromises()
  await page.get('input').setValue('abandon')
  await page.get('.submit-answer').trigger('click')
  await switchTo(page, 'CET-6')
  judge.resolve(json({ correct: true, correct_answer: 'abandon' }))
  await flushPromises()
  expect(reviews).toEqual([{ book: 'cet4', en: 'abandon', remembered: true }])
  expect(page.get('.prompt').text()).toBe('紧凑的')
  expect(page.get('.stat').text()).toContain('0 / 0')
  expect(page.find('.verdict').exists()).toBe(false)
  await switchTo(page, 'CET-4')
  expect(page.get('.verdict').text()).toContain('abandon')
  expect(page.get('.stat').text()).toContain('1 / 1')
})

it('keeps the prompt, draft and late score with the submitted writing level', async () => {
  const grade = deferred<Response>()
  const requests: any[] = []
  vi.stubGlobal('fetch', async (url: string, init?: RequestInit) => {
    if (url.endsWith('review-stream')) {
      requests.push(JSON.parse(String(init?.body)))
      return grade.promise
    }
    return json({ models: [{ id: 'deepseek-flash', name: 'model' }], themes: [], genres: [] })
  })
  localStorage.setItem('cet-agent-writing-page', 'review')
  const page = mount(WritingView, { global: { stubs: { WritingWorkflow: true } } })
  await flushPromises()
  await page.get('textarea').setValue('Prompt four')
  await page.get('.essay-input').setValue('Essay four')
  await page.get('.form-foot button').trigger('click')
  await switchTo(page, 'CET-6')
  expect(page.get<HTMLTextAreaElement>('textarea').element.value).toBe('')
  expect(page.get<HTMLTextAreaElement>('.essay-input').element.disabled).toBe(false)
  await page.get('.essay-input').setValue('Essay six')
  const result = { score: 11, summary: 'Grade four', strengths: [], priorities: [], evidence: [] }
  grade.resolve(
    new Response(
      'event: node\ndata: ' +
        JSON.stringify({ node: 'fuse', data: { final_result: result } }) +
        '\n\nevent: done\ndata: {}\n\n'
    )
  )
  await flushPromises()
  expect(page.text()).not.toContain('Grade four')
  await switchTo(page, 'CET-4')
  expect(page.get<HTMLTextAreaElement>('.essay-input').element.value).toBe('Essay four')
  expect(page.text()).toContain('Grade four')
  expect(requests[0]).toMatchObject({ level: 'CET-4', topic: 'Prompt four', essay: 'Essay four' })
  await switchTo(page, 'CET-6')
  expect(page.get<HTMLTextAreaElement>('.essay-input').element.value).toBe('Essay six')
})

it('sends a fresh level-specific chat and delivers a late reply only to its conversation', async () => {
  const pending = deferred<Response>()
  const requests: any[] = []
  vi.stubGlobal('fetch', async (url: string, init?: RequestInit) => {
    if (url !== '/api/chat') return json({})
    const request = JSON.parse(String(init?.body))
    requests.push(request)
    return request.level === 'CET-4' ? pending.promise : new Response('')
  })
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [{ path: '/', component: ChatView }]
  })
  await router.push('/')
  const page = mount(ChatView, { global: { plugins: [router], stubs: { LearningModel: true } } })
  await page.get('textarea').setValue('Question four')
  await page.get('form').trigger('submit')
  await switchTo(page, 'CET-6')
  expect(page.text()).not.toContain('Question four')
  await page.get('textarea').setValue('Question six')
  await page.get('form').trigger('submit')
  pending.resolve(
    new Response(
      new ReadableStream({
        start(controller) {
          const encoder = new TextEncoder()
          controller.enqueue(encoder.encode('event: meta\r\ndata: {"mode":"reading"}\r\n\r'))
          controller.enqueue(
            encoder.encode('\nevent: delta\r\ndata: {"text":"Answer four"}\r\n\r\n')
          )
          controller.close()
        }
      })
    )
  )
  await flushPromises()
  expect(page.text()).not.toContain('Answer four')
  expect(requests[1]).toEqual({
    level: 'CET-6',
    skill_id: null,
    mode: null,
    audio: true,
    mic: true,
    messages: [{ role: 'user', content: 'Question six' }]
  })
  await switchTo(page, 'CET-4')
  expect(page.get('.mode-chip').text()).toBe('阅读')
  expect(page.text()).toContain('Answer four')
})

it('switches reading workspaces with independent questions and answers, even on a late load', async () => {
  const late = deferred<Response>()
  const exercise = (n: number) => ({
    id: n,
    level: 'cet' + n,
    source: 'exam',
    exam_year: 2025,
    exam_month: 6,
    set_no: 1,
    exercise_type: 'banked_cloze',
    title: 'Exam ' + n,
    questions: [{ q_no: 26 }],
    content: { word_bank: ['term'], passages: [{ text: 'Article ' + n }] }
  })
  vi.stubGlobal('fetch', async (url: string) => {
    if (url.includes('catalog')) return json({ years: [2025] })
    if (url.includes('exercises?')) return json([exercise(url.includes('cet6') ? 6 : 4)])
    return url.endsWith('/6') ? late.promise : json(exercise(4))
  })
  const page = mount(ReadingView, { global: { stubs: { LearningModel: true } } })
  await flushPromises()
  await page.get('.exam-module').trigger('click')
  await flushPromises()
  await page.get('.answer-grid select').setValue('C')
  await switchTo(page, 'CET-6')
  expect(page.find('.real-workspace').exists()).toBe(false)
  await page.get('.exam-module').trigger('click')
  await switchTo(page, 'CET-4')
  late.resolve(json(exercise(6)))
  await flushPromises()
  expect(page.get('.real-workspace').text()).toContain('Article 4')
  expect(page.get<HTMLSelectElement>('.answer-grid select').element.value).toBe('C')
  await switchTo(page, 'CET-6')
  expect(page.get('.real-workspace').text()).toContain('Article 6')
  expect(page.get<HTMLSelectElement>('.answer-grid select').element.value).toBe('')
})

it('keeps saved words, daily assignments and late stories with the source book', async () => {
  const slow = deferred<Response>()
  const six = deferred<Response>()
  const entry = (id: number) => ({
    id,
    word: 'word' + id,
    level: 'cet' + id,
    meaning: '释义',
    example: 'example'
  })
  for (const book of ['cet4', 'cet6'])
    localStorage.setItem(
      'cet-agent-wordbook-plan-' + book,
      JSON.stringify({ totalDays: 1, startDate: '2026-01-01' })
    )
  vi.stubGlobal('fetch', async (url: string) => {
    if (url.includes('/lists?')) return json([{ list_no: 1, size: 9 }])
    if (url.includes('/list/'))
      return json({
        words: Array.from({ length: 9 }, (_, id) => ({ id, en: 'test' + id, zh: '词' }))
      })
    if (url.endsWith('/story')) return slow.promise
    return url.includes('cet6') ? six.promise : json([entry(4)])
  })
  const page = mount(WordLibraryView)
  await flushPromises()
  await page.findAll('.collection-switch button')[1].trigger('click')
  await page.get('.story-generate').trigger('click')
  await switchTo(page, 'CET-6')
  slow.resolve(json({ title: 'Four story', story: 'word4', used_words: ['word4'] }))
  six.resolve(json([entry(6)]))
  await flushPromises()
  expect(page.text()).not.toContain('Four story')
  expect(page.text()).toContain('word6')
  await switchTo(page, 'CET-4')
  expect(page.get('.story-result').text()).toContain('Four story')
})

it('limits listening sections and generated history to the selected level and retains its filters', async () => {
  const urls: string[] = []
  vi.stubGlobal('fetch', async (url: string) => {
    urls.push(url)
    return json([])
  })
  const page = mount(ListeningView, {
    global: {
      stubs: {
        LearningModel: true,
        ListeningStudy: true,
        ListeningCoach: true,
        GenerateListeningDialog: true
      }
    }
  })
  await flushPromises()
  const chips = () => page.findAll('.lis-chip')
  expect(
    chips()
      .map((b) => b.text())
      .join()
  ).toContain('短新闻')
  expect(chips()).toHaveLength(4)
  await chips()[1]!.trigger('click')
  await switchTo(page, 'CET-6')
  expect(page.text()).not.toContain('短新闻')
  expect(page.text()).toContain('讲座')
  expect(urls).toContain('/api/listening/generated?level=cet6&limit=200')
  await switchTo(page, 'CET-4')
  expect(page.get('.lis-chip.active').text()).toContain('短新闻')
})

it('restores a legacy timed paper only under its own level and locks it while running', async () => {
  localStorage.setItem('cet-timed-exam-id', 'mock-six')
  const urls: string[] = []
  const start = new Date().toISOString()
  vi.stubGlobal('fetch', async (url: string) => {
    urls.push(url)
    if (url.includes('/timed-exams/papers')) return json([])
    return json({
      id: 'mock-six',
      level: 'cet6',
      status: 'running',
      phase: 'writing',
      server_time: start,
      started_at: start,
      writing: { prompt: 'Six only', answer: 'A draft' }
    })
  })
  const page = mount(TimedExamView)
  await flushPromises()
  expect(page.text()).not.toContain('Six only')
  expect(page.find('.level-pick').exists()).toBe(false)
  expect(urls).toContain('/api/timed-exams/papers?level=cet4')
  expect(urls.some(url => url.includes('pool/status'))).toBe(false)
  await switchTo(page, 'CET-6')
  expect(page.text()).toContain('Six only')
  expect(localStorage.getItem('cet-timed-exam-id-cet6')).toBe('mock-six')
  expect(page.get('.cet-level-btn').attributes('disabled')).toBeDefined()
  expect((page.get('textarea').element as HTMLTextAreaElement).value).toBe('A draft')
})

it('does not replace in-flight text with a previous poll or save hydrated answers', async () => {
  vi.useFakeTimers({ toFake: ['setInterval', 'clearInterval', 'setTimeout', 'clearTimeout'] })
  try {
    const start = new Date().toISOString()
    localStorage.setItem('cet-timed-exam-id', 'mock-four')
    const saved: unknown[] = []
    vi.stubGlobal('fetch', async (url: string, init?: RequestInit) => {
      if (url.endsWith('/answers')) {
        saved.push(JSON.parse(init!.body as string))
        return json({ saved: true })
      }
      return json({
        id: 'mock-four',
        level: 'cet4',
        status: 'running',
        phase: 'writing',
        server_time: start,
        started_at: start,
        writing: { prompt: 'Writing', answer: 'Earlier text' }
      })
    })
    const page = mount(TimedExamView)
    await flushPromises()
    await vi.advanceTimersByTimeAsync(1300)
    expect(saved).toEqual([])
    await page.get('textarea').setValue('Current draft')
    await vi.advanceTimersByTimeAsync(800)
    expect((page.get('textarea').element as HTMLTextAreaElement).value).toBe('Current draft')
    expect(saved).toEqual([{ writing: 'Current draft' }])
    page.unmount()
  } finally {
    vi.useRealTimers()
  }
})

it('requests only current-level activity and links reading results to reading', async () => {
  const queries: URLSearchParams[] = []
  vi.stubGlobal('fetch', async (url: string) => {
    if (url.includes('/progress/sessions')) {
      const params = new URL(url, 'http://local').searchParams
      queries.push(params)
      return json({
        sessions:
          params.get('module') === 'reading'
            ? [{ id: 1, module: 'reading', score: 80, meta: { exercise_type: 'careful_reading' } }]
            : []
      })
    }
    return new Response('', { status: 503 })
  })
  const page = mount(ProgressView, {
    global: { stubs: { ProgressOrbit: true, ScorePredictionCard: true } }
  })
  await flushPromises()
  expect(queries.length).toBeGreaterThan(1)
  expect(queries.every((q) => q.get('level') === 'cet4')).toBe(true)
  queries.length = 0
  await switchTo(page, 'CET-6')
  await page
    .findAll('.mod-tabs button')
    .find((b) => b.text() === '阅读')!
    .trigger('click')
  await flushPromises()
  expect(queries.every((q) => q.get('level') === 'cet6')).toBe(true)
  expect(page.get('.session-row').attributes('href')).toContain('#/reading')
  expect(page.get('.session-row').text()).toContain('仔细阅读')
})

it('retains a saved paper through network errors, and ignores an old restore after a switch', async () => {
  const delayed = deferred<Response>()
  localStorage.setItem('cet-timed-exam-id-cet4', 'paper-four')
  localStorage.setItem('cet-timed-exam-id-cet6', 'paper-six')
  let attempts = 0
  vi.stubGlobal('fetch', async (url: string) => {
    if (url.endsWith('paper-four')) {
      if (++attempts === 1) return new Response('', { status: 503 })
      return delayed.promise
    }
    return json({
      id: 'paper-six',
      level: 'cet6',
      status: 'ready',
      phase: 'ready',
      server_time: new Date().toISOString()
    })
  })
  const page = mount(TimedExamView)
  await flushPromises()
  expect(page.get('[role=alert]').text()).toContain('已保留进度')
  await page.get('.launch-card button').trigger('click')
  await switchTo(page, 'CET-6')
  delayed.resolve(
    json({
      id: 'paper-four',
      level: 'cet4',
      status: 'running',
      phase: 'writing',
      server_time: new Date().toISOString(),
      writing: { prompt: 'Old prompt', answer: '' }
    })
  )
  await flushPromises()
  expect(page.get('.ready-card').text()).toContain('开始考试')
  expect(page.text()).not.toContain('Old prompt')
  expect(localStorage.getItem('cet-timed-exam-id-cet4')).toBe('paper-four')
})

it('rejects out-of-order listening sets, including a delayed response after changing level', async () => {
  const oldSet = deferred<Response>()
  vi.stubGlobal('fetch', async (url: string) => {
    if (url.endsWith('/sets'))
      return json([
        { level: 'cet4', set_no: 1 },
        { level: 'cet6', set_no: 2 }
      ])
    if (url.includes('/cet4/1')) return oldSet.promise
    if (url.includes('/cet6/2')) return json({ level: 'cet6', set_no: 2, passages: [] })
    return json([])
  })
  const page = mount(ListeningView, {
    global: {
      stubs: {
        LearningModel: true,
        ListeningStudy: true,
        ListeningCoach: true,
        GenerateListeningDialog: true
      }
    }
  })
  await flushPromises()
  await switchTo(page, 'CET-6')
  oldSet.resolve(json({ level: 'cet4', set_no: 1, passages: [] }))
  await flushPromises()
  expect(page.get('.lis-set-tab.active').text()).toContain('第 2 套')
  await switchTo(page, 'CET-4')
  expect(page.get('.lis-set-tab.active').text()).toContain('第 1 套')
})

it('flushes the current mock paper only once on navigation, even when offline', async () => {
  vi.useFakeTimers({ toFake: ['setInterval', 'clearInterval', 'setTimeout', 'clearTimeout'] })
  try {
    const start = new Date().toISOString()
    localStorage.setItem('cet-timed-exam-id-cet4', 'mock-four')
    const requests: string[] = []
    vi.stubGlobal('fetch', async (url: string) => {
      if (url.endsWith('/answers')) {
        requests.push(url)
        return new Response('', { status: 503 })
      }
      return json({
        id: 'mock-four',
        level: 'cet4',
        status: 'running',
        phase: 'writing',
        server_time: start,
        started_at: start,
        writing: { prompt: 'Writing', answer: '' }
      })
    })
    const page = mount(TimedExamView)
    await flushPromises()
    await page.get('textarea').setValue('Before leaving')
    page.unmount()
    await flushPromises()
    await vi.advanceTimersByTimeAsync(4300)
    expect(requests).toEqual(['/api/timed-exams/mock-four/answers'])
  } finally {
    vi.useRealTimers()
  }
})

it('includes archived lectures in the CET-6 recording filter and excludes misplaced news', async () => {
  localStorage.setItem('cet-agent-level', 'CET-6')
  vi.spyOn(HTMLMediaElement.prototype, 'pause').mockImplementation(() => {})
  const passages = ['lecture', 'recording', 'news', 'conversation'].map((section, id) => ({
    id: id + 1,
    level: 'cet6',
    section,
    index_in_section: 1,
    tags: [],
    questions: [],
    transcript: 'Test',
    set_no: 1,
    speakers: 'single',
    audio_start_sec: null,
    audio_end_sec: null
  }))
  vi.stubGlobal('fetch', async (url: string) => {
    if (url.endsWith('/sets')) return json([{ level: 'cet6', set_no: 1 }])
    if (url.endsWith('/set/cet6/1')) return json({ level: 'cet6', set_no: 1, passages })
    return json([])
  })
  const page = mount(ListeningView, {
    global: {
      stubs: {
        LearningModel: true,
        ListeningStudy: true,
        ListeningCoach: true,
        GenerateListeningDialog: true
      }
    }
  })
  await flushPromises()
  const titles = () => page.findAll('.lis-passage-title').map((item) => item.text())
  expect(titles()).toEqual(['讲座 1', '讲座/讲话 1', '长对话 1'])
  await page
    .findAll('.lis-chip')
    .find((chip) => chip.text().includes('讲座'))!
    .trigger('click')
  expect(titles()).toEqual(['讲座 1', '讲座/讲话 1'])
})
