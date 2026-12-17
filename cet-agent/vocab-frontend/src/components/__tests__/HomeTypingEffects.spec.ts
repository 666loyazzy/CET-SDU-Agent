import { mount, flushPromises, type VueWrapper } from '@vue/test-utils'
import { nextTick } from 'vue'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import HomeView from '@/views/HomeView.vue'
import TypingEffects from '@/components/TypingEffects.vue'
import VocabularyMastery from '@/components/VocabularyMastery.vue'
import VocabQuickAssessment from '@/components/VocabQuickAssessment.vue'
import audioManager from '@/utils/audio'
import { DictionaryService } from '@/api/api'
import { fetchList, fetchLists, fetchWord, submitReview, submitListReview, type WordDto } from '@/api/vocab'

const { route, router, typingSound } = vi.hoisted(() => ({
  route: { query: { list: '1' } as Record<string, string> },
  router: { push: vi.fn(), replace: vi.fn() },
  typingSound: { play: vi.fn(), stop: vi.fn(), dispose: vi.fn() },
}))
vi.mock('vue-router', () => ({ useRoute: () => route, useRouter: () => router }))
vi.mock('@/api/api', () => ({ DictionaryService: { getWordMean: vi.fn(async () => ({ data: {} })) } }))
vi.mock('@/api/vocab', () => ({
  fetchList: vi.fn(),
  fetchLists: vi.fn(async () => [{ list_no: 1 }]),
  fetchWord: vi.fn(async () => null),
  fetchToday: vi.fn(async () => ({ lists: [] })),
  submitReview: vi.fn(async () => ({})),
  submitListReview: vi.fn(async () => ({ session_rate: 1, remembered: true })),
  setReviewFlag: vi.fn(async () => ({})),
}))
vi.mock('@/utils/audio', () => ({ default: {
  playLetter: vi.fn(), playOnlineAudio: vi.fn(),
  preloadAllLetters: vi.fn(), preloadAllOnlineAudios: vi.fn(),
} }))
vi.mock('@/utils/typingSound', () => ({ createTypingSound: () => typingSound }))

const wrappers: VueWrapper[] = []
let media: { matches: boolean; addEventListener: ReturnType<typeof vi.fn>; removeEventListener: ReturnType<typeof vi.fn> }

function entry(id: number, en: string, zh: string, zhFull = zh): WordDto {
  return { id, en, zh, zh_full: zhFull, list_no: 1, index_in_list: id - 1 }
}

beforeEach(async () => {
  vi.useFakeTimers()
  vi.clearAllMocks()
  localStorage.clear()
  route.query = { list: '1' }
  vi.mocked(fetchList).mockResolvedValue([entry(1, 'application', '应用', 'n. 应用；申请'), entry(2, 'dog', '狗', '')])
  media = { matches: false, addEventListener: vi.fn(), removeEventListener: vi.fn() }
  vi.stubGlobal('matchMedia', vi.fn(() => media))
  vi.stubGlobal('fetch', vi.fn(async () => ({ ok: true, json: async () => ({ book: 'cet4', total: 24, mastered: 6, source: { title: '考试大纲', url: 'https://cet.neea.edu.cn/' }, counted_by: 'recorded_mastery_mapped_to_syllabus_headword' }) })))
  vi.spyOn(Math, 'random').mockReturnValue(.999)
  vi.spyOn(console, 'log').mockImplementation(() => {})
  // jsdom queues a 0ms storage event for clear(); it is not an effect timer.
  await vi.advanceTimersByTimeAsync(0)
})
afterEach(() => {
  wrappers.splice(0).forEach(wrapper => wrapper.unmount())
  vi.useRealTimers()
  vi.restoreAllMocks()
  vi.unstubAllGlobals()
})

async function practice() {
  const wrapper = mount(HomeView, {
    attachTo: document.body,
    global: { stubs: { TopNav: true, VocabTabs: true, StudyCompanion: true, VocabularyMastery: true, VocabQuickAssessment: true } },
  })
  wrappers.push(wrapper)
  await flushPromises()
  // Settle the list/definition cache's storage events, without advancing any
  // feedback lifetime (260–1080ms). Cleanup assertions still require zero timers.
  await vi.advanceTimersByTimeAsync(0)
  return wrapper
}

async function press(key: string, target: EventTarget = window, options: KeyboardEventInit = {}) {
  target.dispatchEvent(new KeyboardEvent('keydown', { key, bubbles: true, ...options }))
  await nextTick()
}

function displayedWord(wrapper: VueWrapper) {
  return wrapper.findAll('.char').map(cell => cell.element.firstChild?.textContent).join('')
}

describe('typing feedback in the real practice flow', () => {
  it('reveals and hides the answer without filling blanks or counting it as independent recall', async () => {
    const wrapper = await practice()
    const toggle = wrapper.get('.word-answer-toggle')
    const answer = wrapper.get('.word-answer-text')
    expect(toggle.text()).toBe('查看答案')
    expect(toggle.attributes('aria-expanded')).toBe('false')
    expect(answer.text()).toBe('')

    await press('a')
    await toggle.trigger('click')
    expect(toggle.text()).toBe('收起答案')
    expect(toggle.attributes('aria-expanded')).toBe('true')
    expect(answer.text()).toBe('application')
    expect(displayedWord(wrapper)).toBe('a_plication')
    expect(submitReview).not.toHaveBeenCalled()

    await toggle.trigger('click')
    expect(answer.text()).toBe('')
    await press('p', toggle.element)
    expect(displayedWord(wrapper)).toBe('application')
    await toggle.trigger('click')
    await press('ArrowRight')
    expect(submitReview).toHaveBeenCalledWith(1, false)
    expect(displayedWord(wrapper)).toBe('_og')
    expect(toggle.text()).toBe('查看答案')
    expect(answer.text()).toBe('')
  })

  it('emits one local effect per physical key and a distinct completion without advancing or submitting', async () => {
    const wrapper = await practice()
    expect(displayedWord(wrapper)).toBe('__plication')
    expect(wrapper.find('.word-stage .word-meaning').text()).toBe('n. 应用；申请')
    expect(wrapper.find('.word-row').attributes('aria-label')).not.toContain('application')
    expect(DictionaryService.getWordMean).not.toHaveBeenCalled()
    await press('A')
    expect(wrapper.findAll('.typing-burst--correct')).toHaveLength(1)
    expect(displayedWord(wrapper)).toBe('a_plication')
    await press('p', window, { repeat: true })
    expect(displayedWord(wrapper)).toBe('a_plication')
    await press('p')
    expect(wrapper.findAll('.typing-burst--correct')).toHaveLength(2)
    expect(wrapper.findAll('.typing-burst--complete')).toHaveLength(1)
    expect(wrapper.find('.stage-ripple').exists()).toBe(true)
    expect(wrapper.find('.burst-streak').exists()).toBe(true)
    expect(wrapper.findAll('.burst-ring')).toHaveLength(5)
    expect(wrapper.findAll('.filled-char')).toHaveLength(2)
    expect(displayedWord(wrapper)).toBe('application')
    expect(wrapper.find('.practice-hint').text()).toContain('已补全')
    await press('x')
    expect(audioManager.playLetter).toHaveBeenCalledTimes(2)
    expect(typingSound.play.mock.calls).toEqual([['correct'], ['complete']])
    expect(submitReview).not.toHaveBeenCalled()
    expect(submitListReview).not.toHaveBeenCalled()
    await vi.advanceTimersByTimeAsync(1200)
    expect(wrapper.findAll('.typing-burst')).toHaveLength(0)
    expect(wrapper.find('.stage-sweep').exists()).toBe(false)
    expect(wrapper.find('.stage-ripple').exists()).toBe(false)
    expect(vi.getTimerCount()).toBe(0)
  })

  it('anchors virtual hits to the key, handles virtual mistakes and records the original error result', async () => {
    const wrapper = await practice()
    const key = wrapper.find('[data-typing-key="a"]')
    vi.spyOn(key.element, 'getBoundingClientRect').mockReturnValue({ left: 100, top: 200, width: 40, height: 44 } as DOMRect)
    await key.trigger('click')
    expect(wrapper.findAll('.typing-burst--correct').some(burst => (
      burst.attributes('style')?.includes('translate(120px, 222px)')
    ))).toBe(true)
    await wrapper.find('[data-typing-key="x"]').trigger('click')
    expect(wrapper.find('[data-typing-key="x"]').classes()).toContain('key-wrong')
    expect(wrapper.findAll('.burst-cross')).toHaveLength(2)
    expect(displayedWord(wrapper)).toBe('a_plication')
    expect(wrapper.get('.practice-status').text()).toBe('字母不对，再试一次')
    expect(typingSound.play.mock.calls).toEqual([['correct'], ['wrong']])
    const rejectedCell = wrapper.get('.char.hit-wrong').element
    await press('x')
    expect(wrapper.get('.char.hit-wrong').element).not.toBe(rejectedCell)
    expect(typingSound.play).toHaveBeenLastCalledWith('wrong')
    expect(audioManager.playLetter).toHaveBeenCalledTimes(1)
    await wrapper.find('[data-typing-key="p"]').trigger('click')
    expect(wrapper.findAll('.typing-burst--complete')).toHaveLength(1)
    await press('Enter')
    expect(submitReview).toHaveBeenCalledWith(1, false)
    expect(displayedWord(wrapper)).toBe('_og')
    expect(wrapper.find('.word-meaning').text()).toBe('狗')
    expect(wrapper.findAll('.typing-burst')).toHaveLength(0)
  })

  it('keeps notes, native controls, composition and shortcuts out of practice without trapping virtual focus', async () => {
    const wrapper = await practice()
    const input = wrapper.find<HTMLInputElement>('.skill-input')
    input.element.focus()
    await press('a', input.element)
    await press('Enter', input.element)
    input.element.blur()
    await press('a', window, { ctrlKey: true })
    await press('a', window, { isComposing: true })
    await press('Enter', wrapper.find('.mode-btn').element)
    await press('a', wrapper.find('.motion-toggle').element)
    expect(audioManager.playLetter).not.toHaveBeenCalled()
    expect(submitReview).not.toHaveBeenCalled()
    const key = wrapper.find<HTMLButtonElement>('[data-typing-key="a"]')
    key.element.focus()
    await press('a', key.element)
    expect(document.activeElement).toBe(key.element)
    expect(audioManager.playLetter).toHaveBeenCalledTimes(1)
    await press('Enter', key.element)
    expect(submitReview).not.toHaveBeenCalled()
    expect(audioManager.playLetter).toHaveBeenCalledTimes(1)
  })

  it('uses blanks in review mode and preserves space audio and explicit list completion', async () => {
    route.query.review = '1'
    const wrapper = await practice()
    expect(wrapper.find('.practice-caption').text()).toContain('复习模式')
    expect(wrapper.findAll('.blank-char')).toHaveLength(2)
    for (const letter of 'ap') await press(letter)
    expect(wrapper.findAll('.typing-burst--complete')).toHaveLength(1)
    expect(audioManager.playLetter).toHaveBeenCalledTimes(2)
    await press(' ')
    expect(audioManager.playOnlineAudio).toHaveBeenCalledWith('application')
    await wrapper.get('.word-answer-toggle').trigger('click')
    await press('ArrowRight')
    expect(submitReview).toHaveBeenCalledWith(1, true)
    await press('d')
    expect(submitListReview).not.toHaveBeenCalled()
    vi.spyOn(window, 'confirm').mockReturnValue(false)
    await press('Enter')
    await flushPromises()
    expect(submitReview).toHaveBeenCalledWith(2, true)
    expect(submitListReview).toHaveBeenCalledWith('cet4', 1)
  })

  it('persists the off switch while spelling, audio and brief error feedback still work', async () => {
    const wrapper = await practice()
    await press('a')
    await wrapper.find('.motion-toggle').trigger('click')
    expect(localStorage.getItem('cet-agent-typing-effects')).toBe('off')
    expect(wrapper.findAll('.typing-burst')).toHaveLength(0)
    await press('x')
    expect(wrapper.find('.playground').classes()).toContain('spelling-wrong')
    await vi.advanceTimersByTimeAsync(400)
    expect(wrapper.find('.practice-status').text()).toBe('字母不对，再试一次')
    expect(wrapper.find('.hit-wrong').exists()).toBe(false)
    expect(typingSound.play).toHaveBeenLastCalledWith('wrong')
    await press('p')
    expect(wrapper.find('.playground').classes()).not.toContain('spelling-wrong')
    expect(audioManager.playLetter).toHaveBeenCalledTimes(2)
    expect(wrapper.findAll('.typing-burst')).toHaveLength(0)
    expect(wrapper.find('.stage-sweep').exists()).toBe(false)
    wrapper.unmount()
    wrappers.pop()
    const remounted = await practice()
    expect(remounted.find('.motion-toggle').attributes('aria-pressed')).toBe('false')
  })

  it('respects reduced motion initially and on change, and clears visibility and unmount work', async () => {
    media.matches = true
    const wrapper = await practice()
    await press('a')
    expect(wrapper.findAll('.typing-burst')).toHaveLength(0)
    expect(wrapper.find('.motion-toggle').text()).toContain('已减弱')
    const onChange = media.addEventListener.mock.calls[0][1]
    media.matches = false
    onChange()
    await nextTick()
    await press('p')
    expect(wrapper.findAll('.typing-burst--correct')).toHaveLength(1)
    media.matches = true
    onChange()
    await nextTick()
    expect(wrapper.findAll('.typing-burst')).toHaveLength(0)
    media.matches = false
    onChange()
    await nextTick()
    await press('Enter')
    await vi.advanceTimersByTimeAsync(0) // Flush storage events from advancing a word.
    await press('x')
    document.dispatchEvent(new Event('visibilitychange'))
    await nextTick()
    expect(wrapper.findAll('.typing-burst')).toHaveLength(0)
    await press('x')
    wrapper.unmount()
    wrappers.pop()
    expect(media.removeEventListener).toHaveBeenCalledWith('change', onChange)
    expect(typingSound.dispose).toHaveBeenCalledOnce()
    expect(vi.getTimerCount()).toBe(0)
    vi.mocked(audioManager.playLetter).mockClear()
    await press('d')
    expect(audioManager.playLetter).not.toHaveBeenCalled()
  })

  it('persists the sound toggle separately from motion and word pronunciation', async () => {
    const wrapper = await practice()
    const toggle = wrapper.get('.sound-toggle')
    expect(toggle.attributes('aria-pressed')).toBe('true')
    await toggle.trigger('click')
    expect(localStorage.getItem('cet-agent-typing-sound')).toBe('off')
    expect(typingSound.stop).toHaveBeenCalledOnce()
    await press('x')
    expect(wrapper.find('.burst-cross').exists()).toBe(true)
    expect(typingSound.play).not.toHaveBeenCalled()
    await wrapper.get('.word-listen').trigger('click')
    expect(audioManager.playOnlineAudio).toHaveBeenCalledWith('application')
    wrapper.unmount()
    wrappers.pop()

    const remounted = await practice()
    const restoredToggle = remounted.get('.sound-toggle')
    expect(restoredToggle.attributes('aria-pressed')).toBe('false')
    await restoredToggle.trigger('click')
    expect(typingSound.play).toHaveBeenLastCalledWith('correct')
    await press('x')
    expect(typingSound.play).toHaveBeenLastCalledWith('wrong')
    expect(localStorage.getItem('cet-agent-typing-sound')).toBe('on')
  })

  it('samples new positions on a new attempt, counts letters only and keeps punctuation visible', async () => {
    vi.mocked(fetchList).mockResolvedValueOnce([entry(1, 'trade-off', '权衡'), entry(2, 'can', '能够')])
    const wrapper = await practice()
    expect(displayedWord(wrapper)).toBe('_rade-off')
    expect(wrapper.findAll('.blank-char')).toHaveLength(1)
    await press('Enter')
    expect(submitReview).toHaveBeenCalledWith(1, false)
    expect(displayedWord(wrapper)).toBe('_an')
    vi.mocked(Math.random).mockReturnValue(0)
    await press('ArrowLeft')
    expect(displayedWord(wrapper)).toBe('t_ade-off')
    await press('r')
    expect(displayedWord(wrapper)).toBe('trade-off')
  })

  it('shows the local Chinese clue for a direct word link outside the current list', async () => {
    route.query.word = 'science'
    vi.mocked(fetchWord).mockResolvedValueOnce(entry(10, 'science', '科学'))
    const wrapper = await practice()
    expect(fetchWord).toHaveBeenCalledWith('cet4', 'science')
    expect(displayedWord(wrapper)).toBe('_cience')
    expect(wrapper.find('.word-meaning').text()).toBe('科学')
    expect(DictionaryService.getWordMean).not.toHaveBeenCalled()
    await press('s')
    expect(displayedWord(wrapper)).toBe('science')
  })
})

describe('bounded event-driven effects', () => {
  it('caps rapid overlapping bursts and cancels every timer when disabled or removed', async () => {
    const wrapper = mount(TypingEffects, { props: { enabled: true } })
    wrappers.push(wrapper)
    const effect = wrapper.vm as unknown as { burst: (target: HTMLElement, kind: string) => void }
    const target = document.createElement('span')
    for (let i = 0; i < 100; i++) effect.burst(target, 'correct')
    await nextTick()
    expect(wrapper.findAll('.typing-burst')).toHaveLength(18)
    expect(vi.getTimerCount()).toBe(18)
    await wrapper.setProps({ enabled: false })
    expect(wrapper.findAll('.typing-burst')).toHaveLength(0)
    expect(vi.getTimerCount()).toBe(0)
    await wrapper.setProps({ enabled: true })
    effect.burst(target, 'complete')
    await nextTick()
    await wrapper.find('.burst-ring').trigger('animationend')
    expect(wrapper.findAll('.typing-burst')).toHaveLength(0)
    effect.burst(target, 'complete')
    wrapper.unmount()
    wrappers.pop()
    expect(vi.getTimerCount()).toBe(0)
  })
})

describe('Home learning data integration', () => {
  it('does not restart mastery requests when a review resolves after leaving Home', async () => {
    let finish!: (value: Awaited<ReturnType<typeof submitReview>>) => void
    vi.mocked(submitReview).mockReturnValueOnce(new Promise(resolve => { finish = resolve }))
    const wrapper = await practice()
    await press('Enter')
    wrapper.unmount(); wrappers.pop()
    vi.mocked(fetch).mockClear()
    finish({ total_num: 1, forget_num: 0, rate: 0, history: '1', flag: 0, last_reviewed_at: null, next_due_at: null })
    await flushPromises()
    expect(fetch).not.toHaveBeenCalled()
  })

  it('loads the official scope and refreshes the current list and mastery after a quick assessment', async () => {
    const wrapper = await practice()
    expect(fetch).toHaveBeenCalledWith('/api/vocab/syllabus-stats?book=cet4', expect.objectContaining({ signal: expect.any(AbortSignal) }))
    expect(wrapper.findComponent(VocabularyMastery).props('stats')).toMatchObject({ total: 24, mastered: 6 })
    vi.mocked(fetchList).mockClear(); vi.mocked(fetchLists).mockClear(); vi.mocked(fetch).mockClear()
    wrapper.findComponent(VocabQuickAssessment).vm.$emit('updated')
    await flushPromises()
    expect(fetchList).toHaveBeenCalledWith('cet4', 1)
    expect(fetchLists).toHaveBeenCalledWith('cet4')
    expect(fetch).toHaveBeenCalledOnce()
    const signal = vi.mocked(fetch).mock.calls[0][1]!.signal!
    wrapper.unmount(); wrappers.pop()
    expect(signal.aborted).toBe(true)
  })

  it('leaves book controls and source summaries out of the typing keyboard handler', async () => {
    const wrapper = await practice()
    const control = document.createElement('div')
    control.setAttribute('data-practice-control', '')
    wrapper.element.appendChild(control)
    await press('ArrowRight', control)
    await press('c', control)
    const summary = document.createElement('summary')
    wrapper.element.appendChild(summary)
    await press('Enter', summary)
    expect(submitReview).not.toHaveBeenCalled()
    expect(audioManager.playLetter).not.toHaveBeenCalled()
    expect(displayedWord(wrapper)).toBe('__plication')
  })
})

it('replaces a deep link including a CET-4-only list before continuing in the other book', async () => {
  route.query = { list: '110', word: 'application', index: '8', review: '1' }
  localStorage.setItem('cet-agent-vocab-list-cet6', '18')
  for (const list_no of [110, 18]) {
    vi.mocked(fetchLists).mockResolvedValueOnce([{ list_no }] as Awaited<ReturnType<typeof fetchLists>>)
  }
  const page = await practice()
  page.getComponent({ name: 'TopNav' }).vm.$emit('level-change', 'CET-6')
  await flushPromises()
  expect(router.replace).toHaveBeenCalledWith({ query: { list: '18', review: '1' } })
  expect(page.get('.typing-title').text()).toContain('L18')
})

it('repairs an obsolete four-only URL on refresh without overwriting the last valid six list', async () => {
  route.query = { list: '110', index: '7', review: '1' }
  localStorage.setItem('cet-agent-level', 'CET-6')
  localStorage.setItem('cet-agent-vocab-list-cet6', '18')
  vi.mocked(fetchLists).mockResolvedValueOnce([{ list_no: 1 }, { list_no: 18 }] as Awaited<ReturnType<typeof fetchLists>>)
  vi.mocked(fetchList).mockImplementationOnce(async (_, list) => list === 18 ? [entry(6, 'adapt', '适应')] : [])
  const page = await practice()
  expect(page.get('.typing-title').text()).toContain('L18')
  expect(router.replace).toHaveBeenCalledWith({ query: { list: '18', review: '1' } })
  expect(localStorage.getItem('cet-agent-vocab-list-cet6')).toBe('18')
  expect(page.get('.word-meaning').text()).toBe('适应')
})

it('keeps private notes and loaded explanations separate for a word shared by both books', async () => {
  localStorage.setItem('word_skills', JSON.stringify({ application: '旧版笔记' }))
  const page = await practice()
  const note = () => page.get<HTMLInputElement>('.skill-input')
  expect(note().element.value).toBe('旧版笔记')
  await note().setValue('四级笔记')
  await press('a')
  await press('p')
  await flushPromises()
  page.getComponent({ name: 'TopNav' }).vm.$emit('level-change', 'CET-6')
  await flushPromises()
  expect(note().element.value).toBe('旧版笔记')
  await note().setValue('六级笔记')
  await press('a')
  await press('p')
  await flushPromises()
  expect(DictionaryService.getWordMean).toHaveBeenLastCalledWith('application', 'cet6')
  page.getComponent({ name: 'TopNav' }).vm.$emit('level-change', 'CET-4')
  await flushPromises()
  expect(note().element.value).toBe('四级笔记')
})
