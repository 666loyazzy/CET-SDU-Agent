import { afterEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import ProgressOrbit from '../ProgressOrbit.vue'
import LearningModel from '../LearningModel.vue'
import { buildOrbitMetrics, type OrbitSessionData } from '../progressOrbitMetrics'
import type { ListSummaryDto, PracticeSessionDto } from '@/api/vocab'

const noSessions: OrbitSessionData = { writing: null, listening: null, speaking: null }
const emptyInput = { book: 'cet4' as const, stats: null, lists: null, activity: null, days: 7 as const, sessions: noSessions }
const session = (module: PracticeSessionDto['module'], score: number | null): PracticeSessionDto => ({ id: 1, module, score, started_at: null, ended_at: null, meta: null })

afterEach(() => { vi.unstubAllGlobals() })

describe('progress orbit data', () => {
  it('preserves unavailable values instead of inventing zero proficiency', () => {
    const metrics = buildOrbitMetrics(emptyInput)
    expect(metrics).toHaveLength(6)
    expect(metrics.every(metric => metric.value === null && metric.ratio === null)).toBe(true)
    const loaded = buildOrbitMetrics({ ...emptyInput, stats: { total_words: 0, reviewed: 0, mastered: 0 }, lists: [], activity: [], sessions: { writing: [], listening: [], speaking: [] } })
    expect(loaded.every(metric => metric.value === 0)).toBe(true)
    expect(loaded[0].ratio).toBeNull()
    expect(loaded[1].ratio).toBeNull()
    expect(loaded[2].ratio).toBe(0)
    expect(loaded[3].ratio).toBeNull()
  })

  it('uses explicit denominators and keeps practice counts separate from coverage', () => {
    const metrics = buildOrbitMetrics({
      ...emptyInput,
      book: 'cet6',
      stats: { total_words: 1000, reviewed: 250, mastered: 40 },
      lists: [{ reviewed: 1 }, { reviewed: 0 }] as ListSummaryDto[],
      activity: [
        { date: '2026-11-01', reviewed: 8, forgot: 2, forget_rate: .25 },
        { date: '2026-11-02', reviewed: 0, forgot: 0, forget_rate: null },
      ],
      sessions: { writing: [session('writing', 0)], listening: [session('listening', null)], speaking: [] },
    })
    expect(metrics.slice(0, 3).map(metric => metric.ratio)).toEqual([.25, .5, 1 / 7])
    expect(metrics[2].facts[0].value).toBe('8 次')
    expect(metrics[0].scope).toContain('CET-6')
    expect(metrics[3].scope).toContain('CET-6')
    expect(metrics[3].value).toBe(1)
    expect(metrics[3].ratio).toBeNull()
    expect(metrics[3].facts[1].value).toBe('0 / 15')
    expect(metrics[4].facts[1].value).toBe('暂无评分')
    expect(metrics[5].value).toBe(0)
  })

  it('caps recent record samples and never converts scores into a composite ability', () => {
    const metrics = buildOrbitMetrics({ ...emptyInput, sessions: { ...noSessions, writing: [...Array.from({ length: 12 }, () => session('writing', 12)), session('listening', 80)] } })
    expect(metrics[3].value).toBe(10)
    expect(metrics[3].ratio).toBeNull()
    expect(metrics[3].facts[1].value).toBe('12 / 15')
  })
})

describe('learning bookcase without WebGL', () => {
  it('keeps every dimension selectable and removes the motion listener on unmount', async () => {
    const removeEventListener = vi.fn()
    vi.stubGlobal('matchMedia', () => ({ matches: true, addEventListener: vi.fn(), removeEventListener }))
    vi.stubGlobal('WebGL2RenderingContext', undefined)
    const wrapper = mount(ProgressOrbit, { props: { metrics: buildOrbitMetrics(emptyInput) } })
    await flushPromises()
    expect(wrapper.find('.model-poster').attributes('src')).toBe(`${import.meta.env.BASE_URL}illustrations/lab/learning-desk.png`)
    expect(wrapper.find('.model-poster').attributes('alt')).toContain('六本学习书')
    expect(wrapper.find('.orbit-mode').exists()).toBe(false)
    expect(wrapper.find('.orbit-controls').exists()).toBe(false)
    const buttons = wrapper.findAll('.orbit-dimensions button')
    expect(buttons).toHaveLength(6)
    await buttons[3].trigger('click')
    expect(buttons[3].attributes('aria-pressed')).toBe('true')
    expect(wrapper.find('.orbit-detail h3').text()).toBe('作文练习')
    expect(wrapper.find('.orbit-value').text()).toContain('—')
    expect(wrapper.find('.orbit-detail a').attributes('href')).toBe(`${import.meta.env.BASE_URL}#/writing`)
    await wrapper.setProps({ metrics: buildOrbitMetrics({ ...emptyInput, sessions: { ...noSessions, writing: [session('writing', null)] } }) })
    expect(wrapper.find('.orbit-value').text()).toContain('1')
    expect(wrapper.text()).toContain('暂无评分')
    expect(wrapper.text()).not.toContain('实心圆点')
    wrapper.unmount()
    expect(removeEventListener).toHaveBeenCalledWith('change', expect.any(Function))
  })

  it('uses the same exact metrics for model picks and native keyboard-accessible buttons', async () => {
    const metrics = buildOrbitMetrics({ ...emptyInput, stats: { total_words: 1000, reviewed: 250, mastered: 40 }, sessions: { writing: [session('writing', 12)], listening: [], speaking: [session('speaking', 80)] } })
    const wrapper = mount(ProgressOrbit, { props: { metrics }, global: { stubs: { LearningModel: { props: ['selectedId'], emits: ['select'], template: '<div />' } } } })
    const model = wrapper.findComponent(LearningModel)
    for (const [index, metric] of metrics.entries()) {
      model.vm.$emit('select', metric.id)
      await wrapper.vm.$nextTick()
      expect(wrapper.find('.orbit-detail h3').text()).toBe(metric.label)
      expect(wrapper.find('.orbit-value strong').text()).toBe(metric.value == null ? '—' : metric.value.toLocaleString())
      expect(wrapper.find('.orbit-detail a').attributes('href')).toBe(metric.href)
      expect(wrapper.findAll('.orbit-dimensions button')[index].attributes('aria-pressed')).toBe('true')
    }
    model.vm.$emit('select', 'unknown')
    await wrapper.vm.$nextTick()
    expect(wrapper.find('.orbit-detail h3').text()).toBe('口语练习')
    const first = wrapper.find('.orbit-dimensions button')
    expect(first.attributes('type')).toBe('button')
    await first.trigger('click')
    expect(model.props('selectedId')).toBe('vocabulary')
    expect(wrapper.find('.orbit-ratio').text()).toBe('覆盖比例 25%')
    wrapper.unmount()
  })
})
