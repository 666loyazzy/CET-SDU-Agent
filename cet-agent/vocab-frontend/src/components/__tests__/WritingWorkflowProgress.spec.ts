import { describe, expect, it, vi, beforeEach } from 'vitest'
import { mount } from '@vue/test-utils'
import WritingWorkflow from '@/components/WritingWorkflow.vue'
import { advanceWritingFlow, newWritingFlow } from '@/utils/writingFlow'

beforeEach(() => {
  vi.stubGlobal(
    'ResizeObserver',
    class {
      observe() {}
      disconnect() {}
    }
  )
})
describe('route-aware progress and animation controls', () => {
  it('finishes all applicable layers when consensus bypasses experts', () => {
    let flow = newWritingFlow()
    for (const node of ['precheck', 'calibrate', 'strict_rater', 'lenient_rater'])
      flow = advanceWritingFlow(flow, node)
    flow = advanceWritingFlow(flow, 'reliability_gate', { reliability: { stable: true } })
    flow = advanceWritingFlow(advanceWritingFlow(flow, 'fuse'), 'score_dimensions')
    const wrapper = mount(WritingWorkflow, {
      props: { flow, running: false, error: '', finished: true }
    })
    const rings = wrapper.findAll('.review-layers circle+circle')
    expect(rings).toHaveLength(3)
    for (const ring of rings) expect(ring.attributes('stroke-dasharray')).toBe('94.25 94.25')
    expect(wrapper.get('.review-layers').text()).toContain('报告生成')
    expect(wrapper.get('[data-node="language_evidence"]').classes()).toContain('skipped')
    wrapper.unmount()
  })
  it('does not paint skipped layers complete after invalid input', () => {
    let flow = advanceWritingFlow(newWritingFlow(), 'precheck', { precheck: { eligible: false } })
    flow = advanceWritingFlow(flow, 'invalid')
    const wrapper = mount(WritingWorkflow, {
      props: { flow, running: false, error: '', finished: true }
    })
    expect(wrapper.findAll('.review-layers circle+circle')[2].attributes('stroke-dasharray')).toBe(
      '0 94.25'
    )
    expect(wrapper.get('.review-layers').text()).toContain('本次未执行')
    wrapper.unmount()
  })
  it('can pause animation without pausing state updates', async () => {
    const wrapper = mount(WritingWorkflow, {
      props: { flow: newWritingFlow(), running: false, error: '', finished: false }
    })
    const toggle = wrapper
      .findAll('.graph-tools button')
      .find((button) => button.text() === '动效开')!
    await toggle.trigger('click')
    expect(wrapper.classes()).toContain('motion-paused')
    expect(toggle.attributes('aria-pressed')).toBe('false')
    await wrapper.setProps({
      flow: advanceWritingFlow(newWritingFlow(), 'calibrate'),
      running: true
    })
    expect(wrapper.get('[data-node="strict_rater"]').classes()).toContain('active')
    wrapper.unmount()
  })
})
