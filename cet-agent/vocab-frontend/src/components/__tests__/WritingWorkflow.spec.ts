import { describe, expect, it, vi, beforeEach } from 'vitest'
import { mount } from '@vue/test-utils'
import WritingWorkflow from '../WritingWorkflow.vue'
import AgentWorkflow from '../AgentWorkflow.vue'
import { advanceWritingFlow, newWritingFlow, type WritingFlow } from '@/utils/writingFlow'

const advance = (flow: WritingFlow, node: string, data = {}) => advanceWritingFlow(flow, node, data)
function rated() {
  let flow = advance(newWritingFlow(), 'precheck', { precheck: { eligible: true } })
  flow = advance(flow, 'calibrate')
  flow = advance(flow, 'strict_rater')
  return advance(flow, 'lenient_rater')
}
beforeEach(() => {
  vi.stubGlobal(
    'ResizeObserver',
    class {
      observe() {}
      disconnect() {}
    }
  )
})
describe('completed-event routing', () => {
  it('waits for both independent groups in either completion order', () => {
    for (const order of [
      ['strict_rater', 'lenient_rater'],
      ['lenient_rater', 'strict_rater']
    ]) {
      let flow = advance(newWritingFlow(), 'calibrate')
      flow = advance(flow, order[0])
      expect(flow.waiting).toEqual([order[1]])
      flow = advance(flow, order[1])
      expect(flow.waiting).toEqual(['reliability_gate'])
    }
  })
  it('does not finish the report when a consensus score first arrives', () => {
    let flow = advance(rated(), 'reliability_gate', { reliability: { stable: true } })
    expect(flow.route).toBe('fusion')
    flow = advance(flow, 'fuse')
    expect(flow.waiting).toEqual(['score_dimensions'])
    expect(advance(flow, 'score_dimensions').waiting).toEqual([])
  })
  it('rechecks after additional ratings, then waits for all three experts', () => {
    let flow = advance(rated(), 'reliability_gate', { reliability: { stable: false } })
    expect(flow.waiting).toEqual(['additional_scoring'])
    flow = advance(flow, 'additional_scoring')
    expect(flow.completed).not.toContain('reliability_gate')
    flow = advance(flow, 'reliability_gate', { reliability: { stable: false } })
    expect(flow.route).toBe('review')
    flow = advance(flow, 'dispatch_review')
    flow = advance(flow, 'coherence_evidence')
    flow = advance(flow, 'language_evidence')
    expect(flow.waiting).toEqual(['task_content_evidence'])
    flow = advance(flow, 'task_content_evidence')
    expect(flow.waiting).toEqual(['critic'])
    flow = advance(flow, 'critic')
    expect(flow.waiting).toEqual(['chief_examiner'])
    flow = advance(flow, 'chief_examiner')
    expect(flow.waiting).toEqual(['score_dimensions'])
  })
  it('can reach consensus after an additional review', () => {
    let flow = advance(rated(), 'reliability_gate', { reliability: { stable: false } })
    flow = advance(flow, 'additional_scoring')
    flow = advance(flow, 'reliability_gate', { reliability: { stable: true } })
    expect(flow.waiting).toEqual(['fuse'])
    expect(flow.route).toBe('fusion')
  })
  it('stops at invalid input without scheduling any reviewers', () => {
    let flow = advance(newWritingFlow(), 'precheck', { precheck: { eligible: false } })
    expect(flow.waiting).toEqual(['invalid'])
    flow = advance(flow, 'invalid')
    expect(flow.route).toBe('invalid')
    expect(flow.waiting).toEqual([])
  })
})
describe('workflow states', () => {
  it('inspects a node without changing its actual execution state', async () => {
    const wrapper = mount(WritingWorkflow, {
      props: { flow: newWritingFlow(), running: false, error: '', finished: false }
    })
    await wrapper.get('[data-node="language_evidence"]').trigger('click')
    expect(wrapper.get('.node-inspector').text()).toContain('词汇与语法证据')
    expect(wrapper.get('[data-node="language_evidence"]').classes()).toContain('pending')
    expect(wrapper.findAll('[data-node].completed')).toHaveLength(0)
    await wrapper.get('[aria-label="放大流程图"]').trigger('click')
    expect(wrapper.get('.writing-flow-canvas').attributes('style')).toContain('1225px')
    await wrapper.get('[aria-label="流程图恢复全景"]').trigger('click')
    expect(wrapper.get('.writing-flow-canvas').attributes('style')).toContain('980px')
    wrapper.unmount()
  })
  it('shows the whole writing collaboration before submission', () => {
    const wrapper = mount(WritingWorkflow, {
      props: { flow: newWritingFlow(), running: false, error: '', finished: false }
    })
    expect(wrapper.findAll('[data-node]')).toHaveLength(15)
    expect(wrapper.findAll('.active')).toHaveLength(1) // legend only
    expect(wrapper.text()).toContain('多智能体协作评审')
    wrapper.unmount()
  })
  it('retains completed nodes and marks outstanding nodes interrupted', () => {
    const flow = advance(advance(newWritingFlow(), 'calibrate'), 'strict_rater')
    const wrapper = mount(WritingWorkflow, {
      props: { flow, running: false, error: 'stream disconnected', finished: false }
    })
    expect(wrapper.get('[data-node="strict_rater"]').classes()).toContain('completed')
    expect(wrapper.get('[data-node="lenient_rater"]').classes()).toContain('interrupted')
    expect(wrapper.get('[data-node="reliability_gate"]').classes()).toContain('pending')
    wrapper.unmount()
  })
  it('marks unused experts skipped after the fusion route', () => {
    const flow = advance(rated(), 'reliability_gate', { reliability: { stable: true } })
    const wrapper = mount(WritingWorkflow, {
      props: { flow, running: true, error: '', finished: false }
    })
    expect(wrapper.get('[data-node="language_evidence"]').classes()).toContain('skipped')
    expect(wrapper.get('[data-node="fuse"]').classes()).toContain('active')
    wrapper.unmount()
  })
  it('uses latest acoustic state without double-counting repeated trace events', () => {
    const wrapper = mount(AgentWorkflow, {
      props: {
        trace: [
          { id: 'audio.decode', status: 'completed', started_at: 0, finished_at: 1 },
          { id: 'audio.decode', status: 'completed', started_at: 2, finished_at: 3 },
          { id: 'audio.quality', status: 'failed', started_at: 3, finished_at: 4 }
        ]
      }
    })
    expect(wrapper.get('.flow-count').text()).toBe('1 / 9 已处理')
    expect(wrapper.get('[data-stage="audio.quality"]').classes()).toContain('failed')
    expect(wrapper.get('[data-stage="praat.extract"]').classes()).toContain('pending')
    wrapper.unmount()
  })
})
