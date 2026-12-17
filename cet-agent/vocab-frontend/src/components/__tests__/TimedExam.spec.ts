import { computed, ref } from 'vue'
import { mount, flushPromises, enableAutoUnmount } from '@vue/test-utils'
import { beforeEach, afterEach, expect, it, vi } from 'vitest'
import TimedExamView from '@/views/TimedExamView.vue'
import { readingParts, useExamReading } from '@/composables/useExamReading'
import type { ReadingClock, TimedExam } from '@/api/timedExam'

enableAutoUnmount(afterEach)
beforeEach(() => localStorage.clear())
afterEach(() => {
  vi.restoreAllMocks()
  vi.unstubAllGlobals()
})

const json = (body: unknown) => new Response(JSON.stringify(body))

it('opens the real catalogue without warming AI and requests the chosen set', async () => {
  const calls: string[] = []
  vi.stubGlobal('fetch', async (url: string, init?: RequestInit) => {
    calls.push(url)
    if (url.endsWith('papers?level=cet4')) {
      return json(
        [1, 2, 3].map((n) => ({
          id: 'test-' + n,
          title: '四级第 ' + n + ' 套',
          year: 2025,
          month: 12,
          set_no: n,
          available: true
        }))
      )
    }
    expect(JSON.parse(init!.body as string)).toEqual({
      level: 'cet4',
      source: 'real',
      paper_id: 'test-3'
    })
    return json({
      id: 'mock4',
      level: 'cet4',
      source: 'real',
      status: 'ready',
      phase: 'ready',
      server_time: new Date().toISOString(),
      paper: { title: '四级第 3 套' }
    })
  })
  const page = mount(TimedExamView)
  await flushPromises()
  expect(page.findAll('.past-paper')).toHaveLength(3)
  await page.findAll('.past-paper')[2].trigger('click')
  await page.get('.paper-footer button').trigger('click')
  await flushPromises()
  expect(calls).toEqual(['/api/timed-exams/papers?level=cet4', '/api/timed-exams'])
  expect(page.get('.ready-card').text()).toContain('四级第 3 套')
})

it('switches to the AI pool only by request and can return to real papers', async () => {
  const calls: string[] = []
  vi.stubGlobal('fetch', async (url: string) => {
    calls.push(url)
    if (url.includes('/papers')) return json([])
    return json({
      generation_enabled: false,
      levels: { cet4: { status: 'empty', has_candidate: false } }
    })
  })
  const page = mount(TimedExamView, { global: { stubs: { LearningModel: true } } })
  await flushPromises()
  await page.findAll('.source-switch button')[1].trigger('click')
  await flushPromises()
  expect(calls).toEqual([
    '/api/timed-exams/papers?level=cet4',
    '/api/timed-exams/pool/status?level=cet4'
  ])
  expect(page.get('.ai-choices').text()).toContain('暂不可用')
  await page.findAll('.source-switch button')[0].trigger('click')
  await flushPromises()
  expect(page.find('.ai-choices').exists()).toBe(false)
  expect(calls.at(-1)).toBe('/api/timed-exams/papers?level=cet4')
})

it('charges only the active item, keeps the previous total and accepts overtime', async () => {
  const time = ref(Date.parse('2026-01-01T00:00:00Z'))
  const iso = () => new Date(time.value).toISOString()
  const clock: ReadingClock = { focus: '26', since: iso(), spent_ms: {} }
  const reading_reminders = [
    { type: 'banked_cloze', minutes: 10 },
    { type: 'paragraph_matching', minutes: 15 },
    { type: 'careful_reading', minutes: 20 },
    { type: 'translation', minutes: 25 }
  ]
  const exam = ref({
    id: 'test',
    rules: { reading_reminders },
    reading: { clock, sections: [] }
  } as unknown as TimedExam)
  const timer = useExamReading(
    exam,
    computed(() => time.value)
  )
  timer.resetClock(clock)
  const old = { ...clock }
  vi.stubGlobal('fetch', async (_: string, init: RequestInit) => {
    const { target } = JSON.parse(init.body as string)
    const spent = clock.spent_ms
    spent[clock.focus] = (spent[clock.focus] || 0) + time.value - Date.parse(clock.since)
    clock.since = iso()
    clock.focus = target
    return json({ clock, server_time: iso() })
  })
  const remaining = () => readingParts.map(timer.partRemaining)
  expect(remaining()).toEqual([600, 900, 600, 600, 1500])
  time.value += 72000
  expect(timer.questionRemaining.value).toBe(-12)
  timer.selectQuestion('27')
  await flushPromises()
  time.value += 10000
  expect(timer.questionRemaining.value).toBe(50)
  timer.selectPart(readingParts[3])
  await flushPromises()
  timer.syncClock(old)
  time.value += 27000
  expect(timer.focus.value).toBe('51')
  expect(timer.questionRemaining.value).toBe(93)
  expect(remaining()).toEqual([518, 900, 600, 573, 1500])
  timer.selectPart(readingParts[0])
  await flushPromises()
  expect(timer.focus.value).toBe('27')
  expect(timer.questionRemaining.value).toBe(50)
})

it('reopens completed papers, separates wrong and blank answers and leaves AI opt-in', async () => {
  const calls: string[] = []
  localStorage.setItem('cet-timed-exam-id-cet4', 'done')
  vi.stubGlobal('fetch', async (url: string) => {
    calls.push(url)
    if (url.includes('/papers')) return json([])
    if (url.endsWith('/review')) return json({
      notes: [],
      parts: [{ module: 'listening', label: '听力', questions: [
        { no: 1, chosen: 'D', answer: 'B', explanation: '第一题解析' },
        { no: 2, chosen: '', answer: 'A', explanation: '第二题解析' }
      ] }],
      translation: { answer: 'Draft', prompt: '翻译', analysis: ['Example'] }
    })
    return json({
      id: 'done', level: 'cet4', status: 'completed', phase: 'completed', source: 'real',
      server_time: new Date().toISOString(), paper: { title: '真题' },
      result: { reading: { correct: 0, total: 30 }, listening: { correct: 0, total: 25 } }
    })
  })
  const page = mount(TimedExamView)
  await flushPromises()
  expect(page.get('.recap article').text()).toContain('第一题解析')
  await page.findAll('.recap .filter button')[2].trigger('click')
  expect(page.get('.recap article').text()).toContain('第二题解析')
  expect(page.findAll('.recap .numbers button')).toHaveLength(1)
  await page.findAll('.recap nav button')[3].trigger('click')
  expect(page.get('.submitted').text()).toContain('Draft')
  expect(calls.every(url => url.startsWith('/api/timed-exams/'))).toBe(true)
  await page.get('.exam-hero button').trigger('click')
  await flushPromises()
  await page.get('.past-results button').trigger('click')
  await flushPromises()
  expect(page.get('.recap article').text()).toContain('第一题解析')
})
