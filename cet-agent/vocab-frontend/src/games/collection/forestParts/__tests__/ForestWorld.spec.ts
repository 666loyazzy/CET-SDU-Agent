import { mount } from '@vue/test-utils'
import { describe, expect, it, vi } from 'vitest'
import ForestWorld from '../../ForestWorld.vue'
import { forest } from '../../forest'
import { moveTo, newRun, passedCount, submitAnswer } from '../../progress'
import type { StageProps } from '../../stageKit'

const solutions = {
  cet4: [[1], [1, 2, 0], [3, 1], [2, 3, 0], [2], [1, 0]],
  cet6: [[2], [2, 1, 0], [2, 0], [1, 0, 3], [1], [3, 1]]
}

function setup(book: StageProps['book'], index: number): StageProps {
  const stage = forest.stages[index]
  const data = stage[book]
  return {
    mode: 'play',
    index,
    total: forest.stages.length,
    book,
    stage,
    data,
    order: data.options.map((_, id) => id).reverse(),
    selected: [],
    passed: false,
    errors: 0,
    ending: false
  }
}

describe.each(['cet4', 'cet6'] as const)('ForestWorld %s', (book) => {
  it('connects the two views with the six-stage run, including retries and unordered evidence', async () => {
    const run = newRun(forest, book)
    for (const [index, solution] of solutions[book].entries()) {
      moveTo(forest, book, run, index)
      const turn = run.turns[run.current]
      const base = setup(book, index)
      const { data, stage, order } = base
      turn.order = order
      turn.heard = stage.mode === 'listen'
      turn.shown = data.lines.length

      const scene = mount(ForestWorld, { props: { ...base, mode: 'scene' } })
      const initial = scene.html()
      expect(scene.findAll('button')).toHaveLength(0)
      expect(scene.find('svg').attributes('aria-label')).toBeTruthy()

      const view = mount(ForestWorld, { props: base })
      const controls = view.findAll('button[data-option-id]')
      expect(controls.map((b) => Number(b.attributes('data-option-id')))).toEqual(order)
      controls.forEach((b, n) => expect(b.text()).toContain(data.options[order[n]]))
      const submit = view.get<HTMLButtonElement>('[data-submit]')
      expect(view.findAll('[data-submit]')).toHaveLength(1)
      expect(submit.element.disabled).toBe(true)
      const click = async (id: number) => {
        const control = view.get('[data-option-id="' + id + '"]')
        await control.trigger('click')
        expect(view.emitted('choose')?.at(-1)).toEqual([id])
        if (turn.selected.includes(id)) turn.selected = turn.selected.filter((n) => n !== id)
        else turn.selected = stage.kind === 'pick' ? [id] : [...turn.selected, id]
        await view.setProps({ selected: turn.selected })
        await scene.setProps({ selected: turn.selected })
        expect(control.attributes('aria-pressed')).toBe(String(turn.selected.includes(id)))
        expect(submit.element.disabled).toBe(turn.selected.length !== solution.length)
      }
      const alternative = order.find((id) => !solution.includes(id))!
      for (const id of [alternative, ...solution.slice(1)]) await click(id)
      expect(
        view.get<HTMLButtonElement>('[data-option-id="' + solution[0] + '"]').element.disabled
      ).toBe(stage.kind !== 'pick')
      await submit.trigger('click')
      expect(view.emitted('submit')).toHaveLength(1)
      submitAnswer(forest, book, run)
      expect(turn.errors).toBe(1)
      expect(turn.passed).toBe(false)
      await view.setProps({ errors: turn.errors })
      await click(alternative)
      await click(solution[0])
      await view.get('.forest-reset').trigger('click')
      expect(view.emitted('clear')).toHaveLength(1)
      turn.selected = []
      await view.setProps({ selected: [] })
      expect(submit.element.disabled).toBe(true)
      for (const id of solution) await click(id)
      if (stage.kind === 'order') {
        for (const [i, id] of solution.entries()) {
          expect(view.get('[data-option-id="' + id + '"] .forest-check').text()).toBe(String(i + 1))
        }
      }
      await submit.trigger('click')
      expect(view.emitted('submit')).toHaveLength(2)
      submitAnswer(forest, book, run)
      expect(turn.passed).toBe(true)
      await view.setProps({ passed: true })
      await scene.setProps({ passed: true })
      expect(scene.html()).not.toBe(initial)
      expect(submit.element.disabled).toBe(true)
      expect(controls.every((button) => button.attributes('disabled') !== undefined)).toBe(true)
      expect(view.get<HTMLButtonElement>('.forest-reset').element.disabled).toBe(true)
      if (index === run.total - 1) {
        await scene.setProps({ ending: true })
        expect(scene.get('svg').attributes('aria-label')).toContain('纪念章')
      }
      view.unmount()
      scene.unmount()
    }
    expect(passedCount(run)).toBe(6)
    expect(run.completed).toBe(1)
  })
  it('renders the photo pair at a second magnification without changing the answer', async () => {
    const props = setup(book, 2)
    const view = mount(ForestWorld, { props })
    const photo = view.get('svg.forest-snapshot')
    const previous = photo.attributes('viewBox')
    await view.get('.forest-tools button').trigger('click')
    expect(photo.attributes('viewBox')).not.toBe(previous)
    expect(view.emitted('choose')).toBeUndefined()
    view.unmount()
  })
  it('clears the tape preview when the order changes, even without audio support', async () => {
    vi.useFakeTimers()
    const view = mount(ForestWorld, { props: { ...setup(book, 1), selected: [3, 0] } })
    try {
      await view.get('.forest-tape button').trigger('click')
      expect(view.get('.forest-tape-active').text()).toContain('微弱的哨声')
      await vi.advanceTimersByTimeAsync(650)
      expect(view.get('.forest-tape-active').text()).toContain('上扬音')
      await view.setProps({ selected: [0] })
      expect(view.find('.forest-tape-active').exists()).toBe(false)
    } finally {
      view.unmount()
      vi.useRealTimers()
    }
  })
})
