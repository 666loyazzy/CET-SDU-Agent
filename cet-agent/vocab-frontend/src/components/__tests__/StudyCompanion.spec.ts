import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { mount, type VueWrapper } from '@vue/test-utils'
import StudyCompanion from '../StudyCompanion.vue'
import { CET_EXAMS, STUDY_LINES, examCountdown, nextStudyLine } from '@/config/cetStudy'

let wrapper: VueWrapper | undefined
beforeEach(() => { vi.useFakeTimers(); vi.setSystemTime(new Date('2026-12-12T08:59:59+08:00')); vi.stubGlobal('IntersectionObserver', undefined) })
afterEach(() => { wrapper?.unmount(); wrapper = undefined; vi.restoreAllMocks(); vi.unstubAllGlobals(); vi.useRealTimers() })

describe('official exam schedule', () => {
  it('uses separate China-time starts and never invents another session', () => {
    const start = Date.parse(CET_EXAMS.cet4.startsAt)
    expect(start).toBe(Date.parse('2026-12-12T01:00:00Z'))
    expect(Date.parse(CET_EXAMS.cet6.startsAt) - start).toBe(6 * 3600000)
    expect(examCountdown('cet4', start - 1000)).toMatchObject({ state: 'upcoming', days: 0, hours: 0, minutes: 0, seconds: 1 })
    expect(examCountdown('cet4', start).state).toBe('ongoing')
    expect(examCountdown('cet4', Date.parse(CET_EXAMS.cet4.endsAt)).state).toBe('finished')
    expect(examCountdown('cet6', Date.parse(CET_EXAMS.cet4.endsAt)).state).toBe('upcoming')
    expect(examCountdown('cet4', Date.parse('2027-07-01T00:00:00Z'))).toMatchObject({ state: 'finished', days: 0, seconds: 0 })
  })

  it('switches at the start, pauses in a hidden tab and removes its timer on unmount', async () => {
    wrapper = mount(StudyCompanion, { props: { book: 'cet4' } })
    expect(wrapper.find('[role="timer"]').attributes('aria-label')).toContain('1 秒')
    await vi.advanceTimersByTimeAsync(1000)
    expect(wrapper.text()).toContain('考试进行中')
    const hidden = vi.spyOn(document, 'hidden', 'get').mockReturnValue(true)
    document.dispatchEvent(new Event('visibilitychange'))
    expect(vi.getTimerCount()).toBe(0)
    hidden.mockReturnValue(false)
    document.dispatchEvent(new Event('visibilitychange'))
    expect(vi.getTimerCount()).toBe(1)
    wrapper.unmount(); wrapper = undefined
    expect(vi.getTimerCount()).toBe(0)
  })

  it('shows a finished state without a timer and changes to the afternoon exam on level switch', async () => {
    vi.setSystemTime(new Date('2026-12-12T12:00:00+08:00'))
    wrapper = mount(StudyCompanion, { props: { book: 'cet4' } })
    expect(wrapper.text()).toContain('本次考试已结束')
    expect(vi.getTimerCount()).toBe(0)
    await wrapper.setProps({ book: 'cet6' })
    expect(wrapper.find('[role="timer"]').attributes('aria-label')).toContain('3 小时')
    expect(wrapper.find('a').attributes('href')).toBe(CET_EXAMS.cet6.source)
    expect(vi.getTimerCount()).toBe(1)
  })
})

describe('original encouragement', () => {
  it('chooses another original line without author attribution or an automatic rotation timer', async () => {
    for (let current = 0; current < STUDY_LINES.length; current++) {
      for (const sample of [0, .5, .999999]) {
        const next = nextStudyLine(current, sample)
        expect(next).not.toBe(current)
        expect(STUDY_LINES[next]).toHaveLength(2)
      }
    }
    vi.setSystemTime(new Date('2027-01-01T00:00:00Z'))
    wrapper = mount(StudyCompanion, { props: { book: 'cet4' } })
    const before = wrapper.find('.line-copy').text()
    await wrapper.find('button').trigger('click')
    expect(wrapper.find('.line-copy').text()).not.toBe(before)
    expect(wrapper.find('button').attributes('type')).toBe('button')
    expect(vi.getTimerCount()).toBe(0)
    expect(wrapper.find('cite').exists()).toBe(false)
  })
})
