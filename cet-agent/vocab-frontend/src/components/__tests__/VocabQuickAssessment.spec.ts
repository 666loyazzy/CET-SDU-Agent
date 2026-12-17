import { flushPromises, mount } from '@vue/test-utils'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import QuickAssessment from '../VocabQuickAssessment.vue'
import * as api from '@/api/vocabAssessment'

vi.mock('@/api/vocabAssessment', () => ({ getLatestAssessment: vi.fn(), startAssessment: vi.fn(), answerAssessment: vi.fn(), updateAssessmentMemory: vi.fn() }))
const memory = { enabled: true, skip_verified: true, verified_count: 0, verified_words: [], latest_estimate: null }
const running: api.VocabularyAssessment = {
  id: 'check-one', book: 'cet4', status: 'in_progress',
  progress: { answered: 0, total: 24, max_questions: 24, sample_answered: 0, sample_size: 18, phase: 'sample' },
  question: { id: 'q1', prompt: 'challenge 的意思是？', direction: 'en_to_zh', options: [{ id: 'option-one', text: '挑战' }, { id: 'option-two', text: '记忆' }], allow_unknown: true }, result: null,
}
beforeEach(() => {
  vi.clearAllMocks()
  vi.mocked(api.getLatestAssessment).mockResolvedValue({ assessment: null, memory: { ...memory } })
  vi.mocked(api.startAssessment).mockResolvedValue(structuredClone(running))
})
describe('vocabulary quick assessment', () => {
  it('starts with real server questions and sends unknown as null', async () => {
    const wrapper = mount(QuickAssessment, { props: { book: 'cet4' } })
    await flushPromises()
    await wrapper.get('.vqa-primary').trigger('click'); await flushPromises()
    expect(wrapper.get('h3').text()).toBe('challenge 的意思是？')
    vi.mocked(api.answerAssessment).mockResolvedValue({ ...running, question: { ...running.question!, id: 'q2', prompt: 'next 的意思是？' } })
    await wrapper.get('.vqa-unknown').trigger('click'); await flushPromises()
    expect(api.answerAssessment).toHaveBeenCalledWith('check-one', 'q1', null)
    expect(wrapper.get('h3').text()).toContain('next')
    wrapper.unmount()
  })
  it('does not import a stale book response into the current book', async () => {
    let resolve!: (v: api.VocabularyAssessment) => void
    vi.mocked(api.startAssessment).mockReturnValue(new Promise(r => { resolve = r }))
    const wrapper = mount(QuickAssessment, { props: { book: 'cet4' } })
    await flushPromises(); await wrapper.get('.vqa-primary').trigger('click')
    await wrapper.setProps({ book: 'cet6' }); await flushPromises()
    resolve(running); await flushPromises()
    expect(wrapper.find('h3').exists()).toBe(false)
    expect(wrapper.text()).not.toContain('challenge')
    wrapper.unmount()
  })
  it('shows measured estimate bounds and sync state without changing mastery', async () => {
    const complete = { ...running, status: 'completed' as const, question: null, progress: { ...running.progress, phase: 'completed' as const }, result: {
      estimate: { value: 1100, lower: 300, upper: 2200, confidence: .95 }, domain: { label: '四级当前词库单词', size: 4543, catalog_total: 4543, excluded: 0 }, sample_size: 18, correct: 9, unknown: 4, confirmation_count: 3, verified_words: ['challenge'], memory_synced: true, method: { description: '分层抽样', interval: '95%抽样区间' },
    } }
    vi.mocked(api.answerAssessment).mockResolvedValue(complete)
    const wrapper = mount(QuickAssessment, { props: { book: 'cet4' } })
    await flushPromises(); await wrapper.get('.vqa-primary').trigger('click'); await flushPromises()
    await wrapper.get('.vqa-options button').trigger('click'); await flushPromises()
    expect(wrapper.text()).toContain('1,100')
    expect(wrapper.text()).toContain('300 — 2,200')
    expect(wrapper.text()).toContain('已同步学习记忆')
    expect(wrapper.emitted('updated')).toHaveLength(1)
    expect(api.updateAssessmentMemory).not.toHaveBeenCalled()
    wrapper.unmount()
  })
  it('retries a start with the same request id after a network error', async () => {
    vi.mocked(api.startAssessment).mockRejectedValueOnce(new Error('网络中断'))
    const wrapper = mount(QuickAssessment, { props: { book: 'cet4' } })
    await flushPromises(); await wrapper.get('.vqa-primary').trigger('click'); await flushPromises()
    expect(wrapper.get('[role=alert]').text()).toContain('网络中断')
    await wrapper.get('[role=alert] button').trigger('click'); await flushPromises()
    expect(vi.mocked(api.startAssessment).mock.calls[0]?.[1]).toEqual(vi.mocked(api.startAssessment).mock.calls[1]?.[1])
    wrapper.unmount()
  })
})
