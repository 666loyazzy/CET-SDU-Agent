import { mount, flushPromises } from '@vue/test-utils'
import { beforeEach, afterEach, describe, expect, it, vi } from 'vitest'
import ListeningCoach from '@/components/ListeningCoach.vue'
import { fetchCoach, coachStep, coachTraining } from '@/api/listeningPractice'
vi.mock('@/api/listeningPractice', () => ({ fetchCoach: vi.fn(), coachStep: vi.fn(), coachTraining: vi.fn() }))
const attempt = { id: 'attempt-001', revealed: false }
const initial = {
  attempt_id: attempt.id, version: 0, stage: 'offered', question: { q_no: 1, stem: 'What happened?', options: { A: 'One', B: 'Two', C: 'Three', D: 'Four' } },
  cause: null, label: '', observation: '', revealed: false, trace: [], unknown_words: [],
  transcript: null, audio_url: '/audio/1', audio_start: null, audio_end: null, focus: null,
  task: null, training_result: null, transfer_result: null,
}
let wrapper: ReturnType<typeof mount>
const button = (text: string) => wrapper.findAll('button').find(b => b.text().includes(text))!
beforeEach(() => {
  vi.resetAllMocks()
  vi.spyOn(HTMLMediaElement.prototype, 'pause').mockImplementation(() => {})
  vi.spyOn(HTMLMediaElement.prototype, 'play').mockResolvedValue()
})
afterEach(() => { wrapper?.unmount(); vi.restoreAllMocks() })
describe('optional listening coaching', () => {
  it('hides source text until the text probe and emits reveal only after completion', async () => {
    vi.mocked(fetchCoach).mockResolvedValue(initial as any)
    wrapper = mount(ListeningCoach, { props: { attempt: attempt as any } })
    await flushPromises()
    expect(wrapper.find('.transcript').exists()).toBe(false)
    vi.mocked(coachStep).mockResolvedValueOnce({ ...initial, version: 1, stage: 'audio_retry' } as any)
    await button('找找原因').trigger('click')
    await flushPromises()
    await button('重听本段').trigger('click')
    await flushPromises()
    await wrapper.findAll('.choices button')[1].trigger('click')
    vi.mocked(coachStep).mockResolvedValueOnce({ ...initial, version: 2, stage: 'text_retry', transcript: 'Research helps people.' } as any)
    await button('提交这一步').trigger('click')
    await flushPromises()
    expect(coachStep).toHaveBeenLastCalledWith(attempt.id, expect.objectContaining({ action: 'answer_audio', audio_played: true, answer: 'B' }))
    expect(wrapper.find('.transcript').text()).toBe('Research helps people.')
    expect(wrapper.emitted('reveal')).toBeUndefined()
    await wrapper.find('input').setValue('research')
    await wrapper.findAll('.choices button')[0].trigger('click')
    vi.mocked(coachStep).mockResolvedValueOnce({ ...initial, version: 3, stage: 'completed', cause: 'vocabulary', label: '报告了生词' } as any)
    await button('提交这一步').trigger('click')
    await flushPromises()
    expect(coachStep).toHaveBeenLastCalledWith(attempt.id, expect.objectContaining({ action: 'answer_text', unknown_words: ['research'] }))
    expect(wrapper.emitted('reveal')).toHaveLength(1)
  })
  it('lets users skip without fabricating a diagnostic result', async () => {
    vi.mocked(fetchCoach).mockResolvedValue(initial as any)
    wrapper = mount(ListeningCoach, { props: { attempt: attempt as any } })
    await flushPromises()
    await button('跳过').trigger('click')
    expect(wrapper.emitted('reveal')).toHaveLength(1)
    expect(coachStep).not.toHaveBeenCalled()
  })
  it('keeps assisted transfer visibly separate and saves its hint usage', async () => {
    const state = { ...initial, stage: 'transfer', revealed: true, cause: 'audio_text_gap',
      task: { transcript: 'Tom bought a blue coat.', stem: 'What did Tom buy?', options: initial.question.options, display_text: false } }
    vi.mocked(fetchCoach).mockResolvedValue(state as any)
    wrapper = mount(ListeningCoach, { props: { attempt: { ...attempt, revealed: true } as any } })
    await flushPromises()
    expect(wrapper.find('.transcript').exists()).toBe(false)
    await button('显示文字辅助').trigger('click')
    await wrapper.findAll('.choices button')[0].trigger('click')
    vi.mocked(coachStep).mockResolvedValueOnce({ ...state, stage: 'done', version: 1,
      transfer_result: { answer: 'A', is_correct: true, script_viewed: true, explanation: '解释', evidence: 'blue coat' } } as any)
    await button('提交复测').trigger('click')
    await flushPromises()
    expect(coachStep).toHaveBeenLastCalledWith(attempt.id, expect.objectContaining({ action: 'transfer_answer', script_viewed: true }))
    expect(wrapper.text()).toContain('文字辅助')
    expect(wrapper.text()).toContain('本次训练与复测已保存')
  })
  it('keeps completed diagnosis available after a generation failure', async () => {
    const completed = { ...initial, stage: 'completed', revealed: true, cause: 'replay_helped' }
    vi.mocked(fetchCoach).mockResolvedValue(completed as any)
    vi.mocked(coachTraining).mockRejectedValue(new Error('服务暂时不可用'))
    wrapper = mount(ListeningCoach, { props: { attempt: { ...attempt, revealed: true } as any } })
    await flushPromises()
    await button('开始针对性练习').trigger('click')
    await flushPromises()
    expect(wrapper.text()).toContain('服务暂时不可用')
    expect(button('开始针对性练习').attributes('disabled')).toBeUndefined()
  })
})
