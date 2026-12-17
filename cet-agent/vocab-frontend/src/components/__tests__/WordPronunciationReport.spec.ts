import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import Report from '../WordPronunciationReport.vue'
import { practice } from './wordPronunciationFixtures'
describe('measured word report', () => {
  it('shows actual comparison and named score dimensions', () => {
    const w = mount(Report, { props: { practice: practice(), referenceAvailable: true } })
    expect(w.text()).toContain('74.0')
    expect(w.text()).toContain('上次 70.0 分')
    expect(w.text()).toContain('+4.0')
    expect(w.find('.wr-radar-value').exists()).toBe(true)
    w.unmount()
  })
  it('does not convert missing values to zero or invent a radar', () => {
    const data = practice()
    data.result!.score.total = null
    data.result!.score.components[0].value = null
    const w = mount(Report, { props: { practice: data, referenceAvailable: false } })
    expect(w.get('.wr-score > strong').text()).toBe('—')
    expect(w.find('.wr-radar-value').exists()).toBe(false)
    w.unmount()
  })
  it('preserves a legitimate zero score and emits only measured replay bounds', async () => {
    const data = practice()
    data.result!.score.total = 0
    const w = mount(Report, { props: { practice: data, referenceAvailable: true } })
    expect(w.get('.wr-score > strong').text()).toBe('0.0')
    await w.get('.wr-phone-detail .wr-actions button').trigger('click')
    expect(w.emitted('play')?.[0]).toEqual([{ source: 'recording', start: 0.2, end: 0.5 }])
    data.result!.phonemes[0].reference_end_s = null
    await w.setProps({ practice: { ...data } })
    expect(w.findAll('.wr-phone-detail button')[1].attributes('disabled')).toBeDefined()
    w.unmount()
  })
  it('normalizes the reference time axis and retains null pitch gaps', () => {
    const w = mount(Report, { props: { practice: practice(), referenceAvailable: true } })
    const path = w.get('.wr-reference-line').attributes('d')
    expect(path).toContain('L225.00')
    expect(path).toContain('M750.00')
    expect(w.text()).toContain('按录音总时长对齐')
    w.unmount()
  })
  it('sends a specific question and respects resynthesis availability', async () => {
    const data = practice()
    data.result!.resynthesis = { available: false }
    const w = mount(Report, { props: { practice: data, referenceAvailable: true } })
    await w.get('.wr-question input').setValue('  词尾怎么练？  ')
    await w.get('.wr-question').trigger('submit')
    expect(w.emitted('coach')?.[0]).toEqual(['词尾怎么练？'])
    expect(w.get('.wr-resynthesis button').attributes('disabled')).toBeDefined()
    w.unmount()
  })
})
