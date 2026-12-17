import { mount, flushPromises } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import WordLibraryView from '@/views/WordLibraryView.vue'
import * as vocab from '@/api/vocab'
import * as savedWords from '@/api/savedWords'

vi.mock('@/api/vocab', () => ({
  fetchLists: vi.fn(),
  fetchList: vi.fn(),
  setReviewFlag: vi.fn(),
}))

vi.mock('@/api/savedWords', () => ({
  deleteSavedWord: vi.fn(),
  fetchSavedWords: vi.fn(),
  generateSavedWordStory: vi.fn(),
  reviewSavedWord: vi.fn(),
  saveSharedWord: vi.fn(),
}))

const sampleWords = [
  { id: 1, en: 'access', zh: '获取', zh_full: 'v. 获取 n. 入口', list_no: 1, index_in_list: 1, review: null },
  { id: 2, en: 'project', zh: '工程', zh_full: 'n. 工程；课题', list_no: 1, index_in_list: 2, review: null },
  { id: 3, en: 'intention', zh: '意图', zh_full: 'n. 打算，意图', list_no: 1, index_in_list: 3, review: null },
  { id: 4, en: 'equivalence', zh: '相等', zh_full: 'n. 等值，相等', list_no: 1, index_in_list: 4, review: null },
  { id: 5, en: 'negotiate', zh: '协商', zh_full: 'v. 谈判，协商', list_no: 1, index_in_list: 5, review: null },
]

function localDay(offset = 0) {
  const date = new Date()
  date.setDate(date.getDate() + offset)
  const year = date.getFullYear()
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  return `${year}-${month}-${day}`
}

function learningSessionDay() {
  const date = new Date()
  if (date.getHours() < 5) date.setDate(date.getDate() - 1)
  const year = date.getFullYear()
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  return `${year}-${month}-${day}`
}

describe('word library study plan', () => {
  beforeEach(() => {
    localStorage.clear()
    localStorage.setItem('cet-agent-level', 'CET-4')
    localStorage.setItem('cet-agent-wordbook-plan-cet4', JSON.stringify({ totalDays: 2, startDate: localDay() }))
    vi.mocked(vocab.fetchLists).mockResolvedValue([
      { list_no: 1, size: 5, reviewed: 0, avg_forget_rate: null, recent_forget_rate: null, ebbinghaus_stage: 0, last_review_date: null, days_until_due: 0, due: false },
    ])
    vi.mocked(vocab.fetchList).mockResolvedValue(sampleWords as any)
    vi.mocked(vocab.setReviewFlag).mockResolvedValue({ word_id: 1, flag: -1 })
    vi.mocked(savedWords.deleteSavedWord).mockResolvedValue(undefined)
    vi.mocked(savedWords.fetchSavedWords).mockResolvedValue([])
  })

  afterEach(() => {
    vi.useRealTimers()
    vi.restoreAllMocks()
  })

  it('distributes the full word list across plan days without an empty final day', async () => {
    localStorage.setItem('cet-agent-wordbook-plan-cet4', JSON.stringify({ totalDays: 2, startDate: localDay(-1), currentDay: 2 }))
    const wrapper = mount(WordLibraryView, { global: { stubs: { TopNav: true, VocabTabs: true } } })
    await flushPromises()
    expect(wrapper.text()).toContain('每天约 3 词')
    expect(wrapper.findAll('.daily-word-row')).toHaveLength(2)
    expect(wrapper.text()).toContain('第 2 天 · 2 词')
    expect(wrapper.find('.review-picker').text()).toContain('第 1 天')
    wrapper.unmount()
  })

  it('reveals a meaning on the first click and marks the word on the second click', async () => {
    const wrapper = mount(WordLibraryView, { global: { stubs: { TopNav: true, VocabTabs: true } } })
    await flushPromises()
    const first = wrapper.find('.daily-word-row')
    expect(first.text()).not.toContain('v. 获取 n. 入口')
    expect(first.find('.word-action').text()).toBe('查看意思')
    await first.find('.word-action').trigger('click')
    expect(first.text()).toContain('v. 获取 n. 入口')
    expect(first.find('.word-action').text()).toBe('标记单词')
    await first.find('.word-action').trigger('click')
    await flushPromises()
    expect(first.classes()).toContain('marked')
    expect(first.find('.word-action').text()).toBe('取消标记')
    expect(vocab.setReviewFlag).toHaveBeenCalledWith({ word_id: 1, flag: -1 })
    await first.find('.word-action').trigger('click')
    await flushPromises()
    expect(first.classes()).not.toContain('marked')
    expect(first.find('.word-action').text()).toBe('标记单词')
    expect(vocab.setReviewFlag).toHaveBeenLastCalledWith({ word_id: 1, flag: 0 })
    wrapper.unmount()
  })

  it('removes an unviewed mastered word until the study plan is restarted', async () => {
    localStorage.setItem('cet-agent-wordbook-marked-cet4', JSON.stringify([1]))
    const wrapper = mount(WordLibraryView, { global: { stubs: { TopNav: true, VocabTabs: true } } })
    await flushPromises()
    const first = wrapper.find('.daily-word-row')
    expect(first.text()).not.toContain('v. 获取 n. 入口')
    await first.find('.mastery-action').trigger('click')
    expect(wrapper.find('.mastery-dialog').text()).toContain('access')
    await wrapper.find('.mastery-dialog .confirm').trigger('click')
    await flushPromises()
    expect(wrapper.findAll('.daily-word-row')).toHaveLength(2)
    expect(JSON.parse(localStorage.getItem('cet-agent-wordbook-mastered-cet4') || '[]')).toEqual([1])
    expect(JSON.parse(localStorage.getItem('cet-agent-wordbook-marked-cet4') || '[]')).toEqual([])
    expect(vocab.setReviewFlag).toHaveBeenCalledWith({ word_id: 1, flag: 0 })
    wrapper.unmount()

    const reloaded = mount(WordLibraryView, { global: { stubs: { TopNav: true, VocabTabs: true } } })
    await flushPromises()
    expect(reloaded.findAll('.daily-word-row')).toHaveLength(2)
    await reloaded.find('.plan-edit').trigger('click')
    await reloaded.find('.plan-settings').trigger('submit')
    await flushPromises()
    expect(JSON.parse(localStorage.getItem('cet-agent-wordbook-mastered-cet4') || '[]')).toEqual([])
    expect(reloaded.findAll('.daily-word-row')).toHaveLength(3)
    reloaded.unmount()
  })

  it('mixes saved words into the daily plan below ten percent and deletes mastered saved words', async () => {
    const tenWords = Array.from({ length: 10 }, (_, index) => ({
      id: index + 1,
      en: `bookword${index + 1}`,
      zh: `释义${index + 1}`,
      zh_full: `释义${index + 1}`,
      list_no: 1,
      index_in_list: index + 1,
      review: null,
    }))
    localStorage.setItem('cet-agent-wordbook-plan-cet4', JSON.stringify({ totalDays: 1, startDate: localDay() }))
    vi.mocked(vocab.fetchLists).mockResolvedValue([
      { list_no: 1, size: 10, reviewed: 0, avg_forget_rate: null, recent_forget_rate: null, ebbinghaus_stage: 0, last_review_date: null, days_until_due: 0, due: false },
    ])
    vi.mocked(vocab.fetchList).mockResolvedValue(tenWords as any)
    vi.mocked(savedWords.fetchSavedWords).mockResolvedValue([
      {
        id: 81,
        word: 'contextual',
        meaning: '与上下文有关的',
        example: 'Contextual clues support reading.',
        example_translation: '上下文线索有助于阅读。',
        level: 'cet4',
        source_module: 'reading',
        source_type: 'exam',
        source_id: 3,
        stage: 0,
        next_due_at: new Date().toISOString(),
        word_id: null,
      },
    ])
    const wrapper = mount(WordLibraryView, { global: { stubs: { TopNav: true, VocabTabs: true } } })
    await flushPromises()
    expect(wrapper.findAll('.daily-word-row')).toHaveLength(11)
    expect(wrapper.findAll('.saved-study-row')).toHaveLength(1)
    expect(wrapper.find('.saved-study-row').text()).toContain('阅读生词')
    expect(1 / 11).toBeLessThanOrEqual(0.1)

    await wrapper.find('.saved-study-row .mastery-action').trigger('click')
    await wrapper.find('.mastery-dialog .confirm').trigger('click')
    await flushPromises()
    expect(savedWords.deleteSavedWord).toHaveBeenCalledWith(81)
    expect(wrapper.find('.saved-study-row').exists()).toBe(false)
    wrapper.unmount()
  })

  it('builds a short contextual article from words in the separate saved-word library', async () => {
    const saved = [
      {
        id: 81,
        word: 'context',
        meaning: '语境',
        example: 'Context helps readers understand a word.',
        example_translation: '语境帮助读者理解单词。',
        level: 'cet4',
        source_module: 'reading',
        source_type: 'exam',
        source_id: 3,
        stage: 0,
        next_due_at: new Date().toISOString(),
        word_id: null,
      },
      {
        id: 82,
        word: 'sustainable',
        meaning: '可持续的',
        example: 'A sustainable choice can reduce waste.',
        example_translation: '可持续的选择可以减少浪费。',
        level: 'cet4',
        source_module: 'listening',
        source_type: 'ai',
        source_id: 7,
        stage: 0,
        next_due_at: new Date().toISOString(),
        word_id: null,
      },
    ]
    vi.mocked(savedWords.fetchSavedWords).mockResolvedValue(saved as any)
    vi.mocked(savedWords.generateSavedWordStory).mockResolvedValue({
      title: 'A Greener Block',
      theme: 'technology',
      theme_label: '科技想象',
      story: 'A sustainable project gave the neighborhood a new context for change.',
      used_words: ['context', 'sustainable'],
      word_count: 11,
      generation_source: 'ai',
    })
    const wrapper = mount(WordLibraryView, { global: { stubs: { TopNav: true, VocabTabs: true } } })
    await flushPromises()
    await wrapper.findAll('.collection-switch button')[1].trigger('click')
    expect(wrapper.find('.story-builder').text()).toContain('生词成文')
    expect(wrapper.find('.story-controls select').exists()).toBe(false)
    await wrapper.find('.story-generate').trigger('click')
    await flushPromises()

    expect(savedWords.generateSavedWordStory).toHaveBeenCalledWith({
      level: 'cet4',
      word_ids: [],
    })
    expect(wrapper.find('.story-result').text()).toContain('A Greener Block')
    expect(wrapper.find('.story-result').text()).toContain('科技想象')
    expect(wrapper.findAll('.story-copy mark').map((item) => item.text())).toEqual([
      'sustainable',
      'context',
    ])
    expect(wrapper.find('.story-result').text()).toContain('语境')
    wrapper.unmount()
  })

  it('lets the learner manually add a word to the current level library', async () => {
    vi.mocked(savedWords.saveSharedWord).mockResolvedValue({
      id: 91,
      word: 'resilient',
      meaning: '有韧性的；能恢复的',
      example: 'The community remained resilient after the storm.',
      example_translation: '',
      level: 'cet4',
      source_module: 'manual',
      source_type: 'manual',
      source_id: 0,
      stage: 0,
      next_due_at: new Date().toISOString(),
      word_id: null,
      already_saved: false,
    })
    const wrapper = mount(WordLibraryView, { global: { stubs: { TopNav: true, VocabTabs: true } } })
    await flushPromises()
    await wrapper.findAll('.collection-switch button')[1].trigger('click')
    await wrapper.find('.story-add').trigger('click')
    expect(wrapper.find('.add-word-dialog').exists()).toBe(true)
    const inputs = wrapper.findAll('.add-word-dialog input')
    await inputs[0].setValue('Resilient')
    await inputs[1].setValue('有韧性的；能恢复的')
    await wrapper.find('.add-word-dialog textarea').setValue('The community remained resilient after the storm.')
    await wrapper.find('.add-word-dialog').trigger('submit')
    await flushPromises()

    expect(savedWords.saveSharedWord).toHaveBeenCalledWith({
      level: 'cet4',
      word: 'resilient',
      meaning: '有韧性的；能恢复的',
      example: 'The community remained resilient after the storm.',
      source_module: 'manual',
      source_type: 'manual',
      source_id: 0,
    })
    expect(wrapper.find('.add-word-dialog').exists()).toBe(false)
    expect(wrapper.find('.word-grid').text()).toContain('resilient')
    wrapper.unmount()
  })

  it('starts the next study day immediately without a page refresh', async () => {
    const wrapper = mount(WordLibraryView, { global: { stubs: { TopNav: true, VocabTabs: true } } })
    await flushPromises()
    expect(wrapper.findAll('.daily-word-row')).toHaveLength(3)
    const nextDay = wrapper.find('.day-complete-panel button')
    expect(nextDay.text()).toContain('开始第 2 天')
    expect(nextDay.attributes('disabled')).toBeDefined()
    for (const row of wrapper.findAll('.daily-word-row')) {
      await row.find('.word-action').trigger('click')
    }
    expect(nextDay.attributes('disabled')).toBeUndefined()
    await nextDay.trigger('click')
    await flushPromises()
    expect(wrapper.text()).toContain('第 2 天 · 2 词')
    expect(wrapper.findAll('.daily-word-row')).toHaveLength(2)
    expect(wrapper.find('.review-picker').text()).toContain('第 1 天')
    expect(JSON.parse(localStorage.getItem('cet-agent-wordbook-plan-cet4') || '{}').currentDay).toBe(2)
    await wrapper.find('.plan-days-trigger').trigger('click')
    expect(wrapper.find('.plan-day-picker-dialog').exists()).toBe(true)
    const dayOne = wrapper.findAll('.plan-day').find((button) => button.text() === '1')
    expect(dayOne).toBeTruthy()
    await dayOne!.trigger('click')
    await flushPromises()
    expect(wrapper.find('.plan-day-picker-dialog').exists()).toBe(false)
    expect(wrapper.text()).toContain('复习第 1 天')
    expect(wrapper.findAll('.daily-word-row')).toHaveLength(3)
    expect(wrapper.find('.daily-word-row').text()).toContain('v. 获取 n. 入口')
    wrapper.unmount()
  })

  it('resets viewed meanings after the 5am learning boundary without clearing focus marks', async () => {
    localStorage.setItem('cet-agent-wordbook-viewed-cet4', JSON.stringify({ 1: [1] }))
    localStorage.setItem('cet-agent-wordbook-viewed-session-cet4', learningSessionDay())
    localStorage.setItem('cet-agent-wordbook-marked-cet4', JSON.stringify([1]))

    const wrapper = mount(WordLibraryView, { global: { stubs: { TopNav: true, VocabTabs: true } } })
    await flushPromises()
    const first = wrapper.find('.daily-word-row')
    expect(first.classes()).toContain('marked')
    expect(first.text()).toContain('v. 获取 n. 入口')
    wrapper.unmount()

    localStorage.setItem('cet-agent-wordbook-viewed-session-cet4', '2000-01-01')
    const reset = mount(WordLibraryView, { global: { stubs: { TopNav: true, VocabTabs: true } } })
    await flushPromises()
    const resetFirst = reset.find('.daily-word-row')
    expect(resetFirst.classes()).toContain('marked')
    expect(resetFirst.text()).not.toContain('v. 获取 n. 入口')
    expect(resetFirst.find('.word-action').text()).toBe('查看意思')
    await resetFirst.find('.word-action').trigger('click')
    expect(resetFirst.text()).toContain('v. 获取 n. 入口')
    expect(resetFirst.classes()).toContain('marked')
    expect(resetFirst.find('.word-action').text()).toBe('取消标记')
    reset.unmount()
  })

  it('collapses meanings automatically at 5am while the page remains open', async () => {
    vi.useFakeTimers()
    vi.setSystemTime(new Date(2026, 9, 17, 4, 59, 59))
    const wrapper = mount(WordLibraryView, { global: { stubs: { TopNav: true, VocabTabs: true } } })
    await flushPromises()
    const first = wrapper.find('.daily-word-row')
    await first.find('.word-action').trigger('click')
    await first.find('.word-action').trigger('click')
    await flushPromises()
    expect(first.text()).toContain('v. 获取 n. 入口')
    expect(first.classes()).toContain('marked')

    vi.advanceTimersByTime(1000)
    await wrapper.vm.$nextTick()
    expect(first.text()).not.toContain('v. 获取 n. 入口')
    expect(first.classes()).toContain('marked')
    expect(first.find('.word-action').text()).toBe('查看意思')
    wrapper.unmount()
  })

  it('shows every numbered day in the study plan picker', async () => {
    localStorage.setItem('cet-agent-wordbook-plan-cet4', JSON.stringify({
      totalDays: 40,
      startDate: localDay(),
      currentDay: 1,
    }))
    const wrapper = mount(WordLibraryView, { global: { stubs: { TopNav: true, VocabTabs: true } } })
    await flushPromises()
    await wrapper.find('.plan-days-trigger').trigger('click')
    const dayButtons = wrapper.findAll('.plan-day')
    expect(dayButtons).toHaveLength(40)
    expect(dayButtons[0].text()).toContain('1')
    expect(dayButtons[39].text()).toContain('40')
    expect(dayButtons[0].classes()).toContain('current')
    expect(dayButtons[39].classes()).toContain('future')
    expect(dayButtons[39].attributes('disabled')).toBeDefined()
    wrapper.unmount()
  })

  it('opens the detailed definition after a long press', async () => {
    const wrapper = mount(WordLibraryView, { global: { stubs: { TopNav: true, VocabTabs: true } } })
    await flushPromises()
    vi.useFakeTimers()
    await wrapper.find('.daily-word-main').trigger('pointerdown')
    vi.advanceTimersByTime(650)
    await wrapper.vm.$nextTick()
    expect(wrapper.find('.definition-dialog').text()).toContain('access')
    expect(wrapper.find('.definition-dialog').text()).toContain('v. 获取 n. 入口')
    wrapper.unmount()
  })
})
