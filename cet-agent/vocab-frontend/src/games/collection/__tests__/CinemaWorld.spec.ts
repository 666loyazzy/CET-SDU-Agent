import { mount } from '@vue/test-utils'
import { afterEach, describe, expect, it, vi } from 'vitest'
import CinemaWorld from '../CinemaWorld.vue'
import { cinema } from '../cinema'
import { moveTo, newRun, submitAnswer } from '../progress'
import type { StageProps } from '../stageKit'

function propsFor(index: number, book: StageProps['book'] = 'cet4'): StageProps {
  const stage = cinema.stages[index]
  const data = stage[book]
  return {
    mode: 'play',
    book,
    stage,
    data,
    index,
    total: cinema.stages.length,
    order: data.options.map((_, id) => id).reverse(),
    selected: [],
    passed: false,
    errors: 0,
    ending: false
  }
}

afterEach(() => {
  vi.useRealTimers()
})

describe.each(['cet4', 'cet6'] as const)('CinemaWorld %s', (book) => {
  it('can edit and grade all six chapters, recover from errors and finish the screening', async () => {
    const run = newRun(cinema, book)
    for (const [index, stage] of cinema.stages.entries()) {
      moveTo(cinema, book, run, index)
      const turn = run.turns[index]
      const props = propsFor(index, book)
      const { data, order } = props
      turn.order = order
      turn.heard = true
      turn.shown = data.lines.length
      const board = mount(CinemaWorld, { props })
      const scene = mount(CinemaWorld, { props: { ...props, mode: 'scene' } })
      const options = board.findAll('button[data-option-id]')
      expect(options.map((b) => Number(b.attributes('data-option-id')))).toEqual(order)
      options.forEach((button, i) => expect(button.text()).toContain(data.options[order[i]]))
      expect(scene.find('button[data-option-id]').exists()).toBe(false)
      expect(board.findAll('button[data-submit]')).toHaveLength(1)
      const submit = board.get('button[data-submit]')
      expect(submit.attributes('disabled')).toBeDefined()

      const update = async () => {
        const state = { selected: turn.selected.slice(), passed: turn.passed, errors: turn.errors }
        await Promise.all([board.setProps(state), scene.setProps(state)])
      }
      const press = async (id: number) => {
        const button = board.get('[data-option-id="' + id + '"]')
        expect(button.attributes('disabled')).toBeUndefined()
        await button.trigger('click')
        expect(board.emitted('choose')?.slice(-1)).toEqual([[id]])
        if (turn.selected.includes(id)) turn.selected = turn.selected.filter((n) => n !== id)
        else turn.selected = stage.kind === 'pick' ? [id] : [...turn.selected, id]
        await update()
        expect(button.attributes('aria-pressed')).toBe(String(turn.selected.includes(id)))
      }
      const wrong = order.find((id) => !data.answer.includes(id))!
      await press(wrong)
      for (const id of data.answer.slice(1)) await press(id)
      expect(submit.attributes('disabled')).toBeUndefined()
      await submit.trigger('click')
      expect(board.emitted('submit')).toHaveLength(1)
      submitAnswer(cinema, book, run)
      await update()
      expect(turn.errors).toBe(1)
      if (stage.kind !== 'pick') {
        expect(
          board.get('[data-option-id="' + data.answer[0] + '"]').attributes('disabled')
        ).toBeDefined()
        await press(wrong)
        expect(submit.attributes('disabled')).toBeDefined()
      } else {
        await press(data.answer[0])
        expect(turn.selected).toHaveLength(1)
      }
      await board.get('[data-clear]').trigger('click')
      expect(board.emitted('clear')).toHaveLength(1)
      turn.selected = []
      await update()
      const solution = stage.kind === 'multi' ? data.answer.slice().reverse() : data.answer
      for (const id of solution) await press(id)
      if (stage.kind === 'order') {
        expect(board.findAll('.cin-name').map((n) => n.text())).toEqual(
          solution.map((id) => data.options[id])
        )
      }
      expect(submit.attributes('disabled')).toBeUndefined()
      await submit.trigger('click')
      expect(board.emitted('submit')).toHaveLength(2)
      submitAnswer(cinema, book, run)
      await update()
      expect(turn.passed).toBe(true)
      expect(submit.attributes('disabled')).toBeDefined()
      expect(options.every((b) => b.attributes('disabled') !== undefined)).toBe(true)
      expect(scene.find('.cin-sparks').exists()).toBe(true)
      expect(scene.find('.cin-flight').exists()).toBe(index === cinema.stages.length - 1)
      scene.unmount()
      board.unmount()
    }
    expect(run.completed).toBe(1)
  })
})

it('places the intertitle into each of the four possible cuts without grading', async () => {
  const board = mount(CinemaWorld, { props: propsFor(3) })
  for (let cut = 0; cut < 4; cut++) {
    await board.setProps({ selected: [cut] })
    const result = ['递线', '接线', '鞠躬']
    result.splice(cut, 0, '借一阵风')
    expect(board.findAll('.cin-name').map((n) => n.text())).toEqual(result)
  }
  expect(board.emitted('submit')).toBeUndefined()
  board.unmount()
})

it('plays the user’s cut, pauses, seeks, and stops when clips change or the board closes', async () => {
  vi.useFakeTimers()
  const board = mount(CinemaWorld, { props: { ...propsFor(1), selected: [3, 1, 2] } })
  const preview = board.get('[data-preview]')
  await preview.trigger('click')
  expect(board.get('[data-viewer]').text()).toContain('窗帘飘动')
  await vi.advanceTimersByTimeAsync(1200)
  expect(board.get('[data-viewer]').text()).toContain('帽子飞走')
  await preview.trigger('click')
  await vi.advanceTimersByTimeAsync(3000)
  expect(board.get('[data-viewer]').text()).toContain('帽子飞走')
  await board.get('[data-cue="2"]').trigger('click')
  expect(board.get('[data-viewer]').text()).toContain('树叶晃动')
  await board.setProps({ selected: [1, 2] })
  expect(board.find('[data-viewer]').exists()).toBe(false)
  await preview.trigger('click')
  board.unmount()
  expect(vi.getTimerCount()).toBe(0)
})
