import { mount, flushPromises, type VueWrapper } from '@vue/test-utils'
import { beforeEach, afterEach, describe, expect, it, vi } from 'vitest'
import type { Ref } from 'vue'
import type {
  WordCatalog,
  WordCoaching,
  WordMemory,
  WordPractice,
  PronunciationEntry
} from '@/api/wordPronunciation'
import Trainer from '../WordPronunciationTrainer.vue'
import Report from '../WordPronunciationReport.vue'
import { entry, memory, practice, deferred } from './wordPronunciationFixtures'
const mocks = vi.hoisted(() => ({
  catalog: vi.fn(),
  word: vi.fn(),
  history: vi.fn(),
  submit: vi.fn(),
  practice: vi.fn(),
  remove: vi.fn(),
  memory: vi.fn(),
  updateMemory: vi.fn(),
  coach: vi.fn(),
  resynthesize: vi.fn()
}))
const recording = vi.hoisted(() => ({
  finish: null as null | ((blob: Blob) => void),
  state: null as Ref<string> | null,
  level: null as Ref<number> | null,
  cancel: vi.fn()
}))
vi.mock('@/api/wordPronunciation', async (importOriginal) => ({
  ...(await importOriginal<object>()),
  wordPronunciationApi: mocks
}))
vi.mock('@/composables/usePronunciationRecorder', async () => {
  const { ref } = await import('vue')
  return {
    usePronunciationRecorder: (callback: (blob: Blob) => void) => {
      const state = ref('idle'),
        level = ref(0)
      recording.finish = callback
      recording.state = state
      recording.level = level
      recording.cancel.mockImplementation(() => {
        state.value = 'idle'
        level.value = 0
      })
      return {
        state,
        level,
        error: ref(''),
        elapsed: ref(1.2),
        start: vi.fn(async () => {
          state.value = 'recording'
        }),
        stop: vi.fn(() => {
          state.value = 'idle'
          callback(new Blob(['audio'], { type: 'audio/webm' }))
        }),
        cancel: recording.cancel
      }
    }
  }
})
const players: FakeAudio[] = []
class FakeAudio {
  src: string
  playbackRate = 1
  preload = ''
  readyState = 1
  duration = 2
  currentTime = 0
  onloadedmetadata: (() => void) | null = null
  ontimeupdate: (() => void) | null = null
  onended: (() => void) | null = null
  onerror: (() => void) | null = null
  play = vi.fn(async () => {})
  pause = vi.fn()
  load = vi.fn()
  removeAttribute = vi.fn()
  constructor(src: string) {
    this.src = src
    players.push(this)
  }
}
let wrappers: VueWrapper[] = []
const revoke = vi.fn(),
  create = vi.fn(() => 'blob:recording')
const catalog = (items = [entry(), entry('world')], page = 1): WordCatalog => ({
  items,
  total: 4543,
  page,
  page_size: 48,
  book: 'cet4'
})
async function boot() {
  const wrapper = mount(Trainer, {
    props: { exercises: [], active: true },
    global: { stubs: { LearningModel: true } }
  })
  wrappers.push(wrapper)
  await flushPromises()
  return wrapper
}
function button(wrapper: VueWrapper, text: string) {
  const found = wrapper.findAll('button').find((b) => b.text() === text)
  if (!found) throw new Error(`Missing button: ${text}`)
  return found
}
async function upload(wrapper: VueWrapper) {
  const input = wrapper.get('input[type=file]')
  const file = new File(['audio'], 'present.wav', { type: 'audio/wav' })
  Object.defineProperty(input.element, 'files', { configurable: true, value: [file] })
  await input.trigger('change')
  return file
}
async function submit(wrapper: VueWrapper) {
  await upload(wrapper)
  await wrapper.get('.word-submit input').setValue(true)
  await button(wrapper, '分析这次发音').trigger('click')
  await flushPromises()
}
beforeEach(() => {
  vi.useFakeTimers()
  vi.clearAllMocks()
  players.length = 0
  mocks.catalog.mockReset().mockResolvedValue(catalog())
  mocks.word.mockReset().mockImplementation(async (word) => entry(word))
  mocks.history.mockReset().mockResolvedValue({ items: [], total: 0 })
  mocks.submit.mockReset().mockResolvedValue({ id: 'p1', status: 'queued' })
  mocks.practice.mockReset().mockResolvedValue(practice())
  mocks.memory.mockReset().mockResolvedValue({ ...memory })
  mocks.updateMemory.mockReset().mockResolvedValue(memory)
  mocks.remove.mockReset().mockResolvedValue(undefined)
  mocks.coach.mockReset()
  mocks.resynthesize.mockReset()
  vi.stubGlobal('Audio', FakeAudio)
  vi.stubGlobal(
    'URL',
    class extends URL {
      static createObjectURL = create
      static revokeObjectURL = revoke
    }
  )
  vi.spyOn(HTMLMediaElement.prototype, 'pause').mockImplementation(() => {})
  vi.spyOn(HTMLMediaElement.prototype, 'load').mockImplementation(() => {})
})
afterEach(() => {
  wrappers.forEach((w) => w.unmount())
  wrappers = []
  vi.useRealTimers()
  vi.restoreAllMocks()
  vi.unstubAllGlobals()
})
describe('word practice desk', () => {
  it('uses catalog counts and server pages, teaching tips and specialties', async () => {
    const w = await boot()
    expect(w.text()).toContain('4,543')
    expect(w.text()).toContain('第 1 / 95 页')
    expect(w.text()).toContain('主重音')
    expect(w.text()).toContain('短促自然')
    mocks.catalog.mockResolvedValueOnce(catalog([entry('world')], 2))
    await button(w, '下一页').trigger('click')
    await flushPromises()
    expect(mocks.catalog.mock.lastCall?.[0].page).toBe(2)
    expect(w.text()).toContain('第 2 / 95 页')
    await button(w, '进入重音与语调专项').trigger('click')
    expect(w.emitted('specialty')).toHaveLength(1)
  })
  it('aborts superseded searches and discards a late catalog', async () => {
    const w = await boot(),
      older = deferred<WordCatalog>()
    mocks.catalog.mockReturnValueOnce(older.promise)
    await w.get('input[type=search]').setValue('old')
    await vi.advanceTimersByTimeAsync(250)
    const signal = mocks.catalog.mock.lastCall?.[1] as AbortSignal
    await w.get('input[type=search]').setValue('new')
    expect(signal.aborted).toBe(true)
    mocks.catalog.mockResolvedValueOnce({ ...catalog([entry('new')]), total: 1 })
    await vi.advanceTimersByTimeAsync(250)
    older.resolve(catalog([entry('stale')]))
    await flushPromises()
    expect(w.get('.word-picker').text()).toBe('new')
  })
  it('aborts old word detail/history and clears the recording on word change', async () => {
    const detail = deferred<PronunciationEntry>()
    mocks.word.mockReturnValueOnce(detail.promise)
    const w = await boot()
    const oldSignal = mocks.word.mock.calls[0][2] as AbortSignal
    await upload(w)
    await button(w, 'world').trigger('click')
    detail.resolve(entry('stale'))
    await flushPromises()
    expect(oldSignal.aborted).toBe(true)
    expect(w.get('h2').text()).toBe('world')
    expect(w.find('audio').exists()).toBe(false)
    expect(revoke).toHaveBeenCalledWith('blob:recording')
  })
  it('plays the server reference slowly and reports missing audio without fallback', async () => {
    const w = await boot()
    await w.get('.slow-toggle input').setValue(true)
    await button(w, '听标准示范').trigger('click')
    await flushPromises()
    expect(players[0].src).toBe('/api/pronunciation/word-references/present')
    expect(players[0].playbackRate).toBe(0.75)
    players[0].onerror?.()
    await flushPromises()
    expect(w.text()).toContain('音频播放失败')
    mocks.word.mockResolvedValueOnce({ ...entry('world'), reference_available: false })
    await button(w, 'world').trigger('click')
    await flushPromises()
    await button(w, '听标准示范').trigger('click')
    expect(w.text()).toContain('标准示范暂不可用')
    expect(players).toHaveLength(1)
  })
  it('requires confirmation, submits once and renders only actual poll stages', async () => {
    const w = await boot()
    await upload(w)
    expect(button(w, '分析这次发音').attributes('disabled')).toBeDefined()
    mocks.practice
      .mockResolvedValueOnce(
        practice({
          status: 'processing',
          result: null,
          trace: [{ id: 'reference.decode', status: 'running' }]
        })
      )
      .mockResolvedValueOnce(practice())
    await w.get('.word-submit input').setValue(true)
    await button(w, '分析这次发音').trigger('click')
    await flushPromises()
    expect(mocks.submit).toHaveBeenCalledTimes(1)
    expect(mocks.submit.mock.lastCall?.slice(1, 4)).toEqual(['present.wav', 'present', 'cet4'])
    expect(w.text()).toContain('读取标准示范')
    expect(w.findComponent(Report).exists()).toBe(false)
    await vi.advanceTimersByTimeAsync(800)
    await flushPromises()
    expect(w.findComponent(Report).exists()).toBe(true)
    expect(w.emitted('busy')?.some(([value]) => value === true)).toBe(true)
  })
  it('retries a failed poll without submitting another recording', async () => {
    mocks.practice.mockRejectedValueOnce(new Error('连接断开')).mockResolvedValueOnce(practice())
    const w = await boot()
    await submit(w)
    expect(w.text()).toContain('连接断开')
    await button(w, '继续查看结果').trigger('click')
    await flushPromises()
    expect(mocks.submit).toHaveBeenCalledTimes(1)
    expect(mocks.practice).toHaveBeenCalledTimes(2)
    expect(w.findComponent(Report).exists()).toBe(true)
  })
  it('ignores a completed poll for a word that was left', async () => {
    const pending = deferred<WordPractice>()
    mocks.practice.mockReturnValueOnce(pending.promise)
    const w = await boot()
    await submit(w)
    const signal = mocks.practice.mock.lastCall?.[1] as AbortSignal
    await button(w, 'world').trigger('click')
    pending.resolve(practice())
    await flushPromises()
    expect(signal.aborted).toBe(true)
    expect(w.get('h2').text()).toBe('world')
    expect(w.findComponent(Report).exists()).toBe(false)
  })
  it('cancels capture and pending submission when deactivated', async () => {
    const pending = deferred<{ id: string; status: 'queued' }>()
    mocks.submit.mockReturnValueOnce(pending.promise)
    const w = await boot()
    await w.get('.word-mic').trigger('click')
    recording.level!.value = 0.6
    await flushPromises()
    expect(w.get('[role=meter]').attributes('aria-valuenow')).toBe('60')
    await w.get('.word-mic').trigger('click')
    await w.get('.word-submit input').setValue(true)
    await button(w, '分析这次发音').trigger('click')
    const signal = mocks.submit.mock.lastCall?.[4] as AbortSignal
    await w.setProps({ active: false })
    pending.resolve({ id: 'late', status: 'queued' })
    await flushPromises()
    expect(signal.aborted).toBe(true)
    expect(recording.cancel).toHaveBeenCalled()
    expect(mocks.practice).not.toHaveBeenCalled()
    expect(w.emitted('busy')?.at(-1)).toEqual([false])
  })
  it('clears memory only after acknowledgment and preserves it on failure', async () => {
    const remembered = {
      ...memory,
      facts: [{ word: 'present', total: 70 }],
      review_words: [{ word: 'present', book: 'cet4' as const, reason: '短元音' }]
    }
    mocks.memory.mockResolvedValue(remembered)
    const pending = deferred<WordMemory>()
    mocks.updateMemory.mockReturnValueOnce(pending.promise)
    const w = await boot()
    await button(w, '清空练习记忆').trigger('click')
    expect(mocks.updateMemory).not.toHaveBeenCalled()
    await button(w, '确认清空').trigger('click')
    expect(w.find('.word-review').exists()).toBe(true)
    pending.reject(new Error('保存失败'))
    await flushPromises()
    expect(w.text()).toContain('保存失败')
    expect(w.find('.word-review').exists()).toBe(true)
    mocks.updateMemory.mockResolvedValueOnce(memory)
    await button(w, '确认清空').trigger('click')
    await flushPromises()
    expect(w.find('.word-review').exists()).toBe(false)
    expect(mocks.updateMemory.mock.lastCall?.[0]).toEqual({ clear: true })
  })
  it('saves goal and memory preference using acknowledged server state', async () => {
    const w = await boot()
    await w.get('#word-memory-goal').setValue('读清词尾')
    mocks.updateMemory.mockResolvedValueOnce({ ...memory, goal: '读清词尾' })
    await w.get('.word-memory-goal').trigger('submit')
    await flushPromises()
    expect(mocks.updateMemory.mock.lastCall?.[0]).toEqual({ goal: '读清词尾' })
    mocks.updateMemory.mockResolvedValueOnce({ ...memory, enabled: false })
    await w.get('[role=switch]').trigger('click')
    await flushPromises()
    expect(w.get('[role=switch]').attributes('aria-checked')).toBe('false')
  })
  it('opens and deletes history only after confirmation', async () => {
    mocks.history.mockResolvedValueOnce({ items: [practice()], total: 1 })
    const w = await boot()
    await w.get('.word-history-open').trigger('click')
    await flushPromises()
    expect(w.findComponent(Report).exists()).toBe(true)
    await button(w, '删除').trigger('click')
    expect(mocks.remove).not.toHaveBeenCalled()
    await button(w, '确认删除').trigger('click')
    await flushPromises()
    expect(mocks.remove).toHaveBeenCalledWith('p1', expect.any(AbortSignal))
    expect(w.findComponent(Report).exists()).toBe(false)
  })
  it('replays bounded evidence and ignores late coaching after deactivation', async () => {
    const pending = deferred<WordCoaching>()
    mocks.coach.mockReturnValueOnce(pending.promise)
    const w = await boot()
    await submit(w)
    w.findComponent(Report).vm.$emit('play', { source: 'reference', start: 0.1, end: 0.25 })
    await flushPromises()
    expect(players[0].currentTime).toBe(0.1)
    players[0].currentTime = 0.26
    players[0].ontimeupdate?.()
    expect(players[0].pause).toHaveBeenCalled()
    w.findComponent(Report).vm.$emit('coach', '怎样调整？')
    await flushPromises()
    const signal = mocks.coach.mock.lastCall?.[2] as AbortSignal
    await w.setProps({ active: false })
    pending.resolve({ summary: '过期建议', evidence_ids: [], steps: [], source: 'local' })
    await flushPromises()
    expect(signal.aborted).toBe(true)
    expect(w.text()).not.toContain('过期建议')
  })
  it('aborts all requests and releases blob audio on unmount', async () => {
    const w = await boot()
    await upload(w)
    const signals = [
      mocks.catalog.mock.lastCall?.[1],
      mocks.word.mock.lastCall?.[2],
      mocks.memory.mock.lastCall?.[0]
    ] as AbortSignal[]
    w.unmount()
    wrappers = []
    expect(signals.every((signal) => signal.aborted)).toBe(true)
    expect(revoke).toHaveBeenCalledWith('blob:recording')
    expect(recording.cancel).toHaveBeenCalled()
  })
})

it('uses the header book for the catalog and memory, without a second book picker', async () => {
  mocks.memory.mockResolvedValue({
    ...memory, review_words: [{ word: 'stray', book: 'cet4', reason: '四级' }]
  })
  const w = mount(Trainer, {
    props: { exercises: [], active: true, book: 'cet6' },
    global: { stubs: { LearningModel: true } }
  })
  wrappers.push(w)
  await flushPromises()
  expect(mocks.catalog.mock.calls[0]![0].book).toBe('cet6')
  expect(mocks.memory.mock.calls[0]![1]).toBe('cet6')
  expect(w.text()).not.toContain('stray')
  expect(w.find('option[value=cet4]').exists()).toBe(false)
})
