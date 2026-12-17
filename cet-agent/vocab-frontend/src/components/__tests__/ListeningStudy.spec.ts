import { mount, flushPromises } from '@vue/test-utils'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import ListeningStudy from '@/components/ListeningStudy.vue'
import { practiceRequest } from '@/api/listeningPractice'
vi.mock('@/api/listeningPractice', () => ({ practiceRequest: vi.fn() }))
const passage = { id: 1, level: 'cet4', is_generated: false, transcript: 'Research helps people.' }
const word = { id: 4, word: 'research', meaning: '研究', sentence: passage.transcript, level: 'cet4',
  stage: 0, next_due_at: '2020-01-01T00:00:00Z', word_id: 1 }
beforeEach(() => { vi.resetAllMocks() })
describe('listening vocabulary', () => {
  it('highlights only the located occurrence of a repeated sentence', async () => {
    vi.mocked(practiceRequest).mockResolvedValue([])
    const transcript = 'Again!  Again!'
    const wrapper = mount(ListeningStudy, { props: { passage: { ...passage, transcript } as any, enabled: true, evidence: 'Again!', evidenceRanges: [{ start: 8, end: 14 }] } })
    await flushPromises()
    expect(wrapper.find('.transcript-body').element.textContent).toBe(transcript)
    const spans = wrapper.findAll('.transcript-sentence')
    expect(spans[0].classes()).not.toContain('evidence')
    expect(spans[1].classes()).toContain('evidence')
    wrapper.unmount()
  })

  it('preserves original paragraphs, speaker labels and spaces with inline sentence playback', async () => {
    vi.mocked(practiceRequest).mockResolvedValue([])
    const transcript = 'M: Dr. Smith arrived.  Did he call?\nW: Yes, at 3.15.\n\nHe called again.'
    const wrapper = mount(ListeningStudy, { props: { passage: { ...passage, transcript } as any, enabled: true } })
    await flushPromises()
    expect(wrapper.find('.transcript-body').element.textContent).toBe(transcript)
    const sentences = wrapper.findAll('.transcript-sentence')
    expect(sentences.map(s => s.text())).toEqual(['Dr. Smith arrived.', 'Did he call?', 'Yes, at 3.15.', 'He called again.'])
    await sentences[1].trigger('click')
    expect(wrapper.emitted('replay')?.[0]).toEqual(['Did he call?', transcript.indexOf('Did he call?')])
    await sentences[2].trigger('keydown.enter')
    expect(wrapper.emitted('replay')?.[1]).toEqual(['Yes, at 3.15.', transcript.indexOf('Yes, at 3.15.')])
    expect(wrapper.findAll('.speaker')).toHaveLength(2)
    wrapper.unmount()
  })

  it('saves the selected word with the source sentence and refreshes the list', async () => {
    vi.mocked(practiceRequest).mockResolvedValueOnce([]).mockResolvedValueOnce({ ...word, already_saved: false }).mockResolvedValueOnce([word])
    const wrapper = mount(ListeningStudy, { props: { passage: passage as any, enabled: true } })
    await flushPromises()
    await wrapper.find('.transcript-sentence').trigger('click')
    expect(wrapper.emitted('replay')?.[0]).toEqual([passage.transcript, 0])
    await wrapper.find('.token').trigger('click')
    const button = wrapper.findAll('button').find(b => b.text() === '加入复习')!
    await button.trigger('click')
    await flushPromises()
    expect(practiceRequest).toHaveBeenCalledWith('saved-words', {
      source: 'exam', passage_id: 1, word: 'research', sentence: passage.transcript, meaning: '',
    })
    expect(wrapper.text()).toContain('已加入生词库')
    expect(wrapper.text()).toContain('生词库复习（1）')
    wrapper.unmount()
  })
  it('hides meanings until revealed and removes a reviewed word from the due queue', async () => {
    vi.mocked(practiceRequest).mockResolvedValueOnce([word]).mockResolvedValueOnce({
      ...word, stage: 1, next_due_at: '2099-01-01T00:00:00Z',
    })
    const wrapper = mount(ListeningStudy, { props: { passage: passage as any, enabled: false } })
    await flushPromises()
    const button = (text: string) => wrapper.findAll('button').find(b => b.text().includes(text))!
    await button('生词库复习').trigger('click')
    expect(wrapper.text()).not.toContain('研究')
    await button('显示释义').trigger('click')
    expect(wrapper.text()).toContain('研究')
    await button('记住了').trigger('click')
    await flushPromises()
    expect(practiceRequest).toHaveBeenLastCalledWith('saved-words/4/review', { remembered: true })
    expect(wrapper.text()).toContain('当前没有待复习生词')
    wrapper.unmount()
  })
})
