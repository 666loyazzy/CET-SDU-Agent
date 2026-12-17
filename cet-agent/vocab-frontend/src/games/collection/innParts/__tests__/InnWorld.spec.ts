import { describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'
import InnWorld from '../../InnWorld.vue'
import { inn } from '../../inn'
import { matchesAnswer } from '../../progress'
import type { StageProps } from '../../stageKit'

const order = [2, 0, 3, 1]
function initial(index: number, book: StageProps['book'], mode: StageProps['mode']): StageProps {
  const stage = inn.stages[index]
  return {
    mode,
    index,
    stage,
    book,
    data: stage[book],
    total: inn.stages.length,
    selected: [],
    order,
    passed: false,
    errors: 0,
    ending: false
  }
}

describe.each(['cet4', 'cet6'] as const)('云上旅舍 %s', (book) => {
  inn.stages.forEach((stage, index) => {
    it(stage.title + ' / accepts parent order, retries, completion and lock', async () => {
      const props = initial(index, book, 'play')
      const board = mount(InnWorld, { props })
      const { answer, options } = props.data
      const choices = board.findAll<HTMLButtonElement>('[data-option-id]')
      expect(choices.map((node) => node.text())).toEqual(order.map((id) => options[id]))
      expect(board.findAll('[data-submit]')).toHaveLength(1)
      const send = board.get<HTMLButtonElement>('[data-submit]')
      expect(send.element.disabled).toBe(true)
      const select = async (id: number) => {
        const node = choices[order.indexOf(id)]
        await node.trigger('click')
        expect(board.emitted('choose')?.at(-1)).toEqual([id])
      }
      const invalid = [order.find((id) => !answer.includes(id))!, ...answer.slice(1)]
      await board.setProps({ selected: invalid })
      expect(send.element.disabled).toBe(false)
      await send.trigger('click')
      expect(matchesAnswer(stage, book, invalid)).toBe(false)
      await board.setProps({ errors: 1 })
      await board.get('.cloudinn-reset').trigger('click')
      expect(board.emitted('clear')).toHaveLength(1)
      await board.setProps({ selected: [] })
      const steps = stage.kind === 'multi' ? [...answer].reverse() : answer
      for (const [n, id] of steps.entries()) {
        await select(id)
        await board.setProps({ selected: steps.slice(0, n + 1) })
        expect(send.element.disabled).toBe(n < answer.length - 1)
        expect(choices[order.indexOf(id)].attributes('aria-pressed')).toBe('true')
        expect(board.findAll('.cloudinn-plug').map((node) => node.text())).toEqual(
          steps.slice(0, n + 1).map((k) => options[k])
        )
      }
      expect(choices.filter((node) => node.element.disabled)).toHaveLength(
        stage.kind === 'pick' ? 0 : options.length - steps.length
      )
      await board.get('.cloudinn-plug').trigger('click')
      expect(board.emitted('choose')?.at(-1)).toEqual([steps[0]])
      await board.setProps({ selected: steps.slice(1) })
      expect(send.element.disabled).toBe(true)
      await board.setProps({ selected: steps })
      expect(matchesAnswer(stage, book, steps)).toBe(true)
      if (stage.kind === 'order')
        expect(matchesAnswer(stage, book, [...steps].reverse())).toBe(false)
      await send.trigger('click')
      expect(board.emitted('submit')).toHaveLength(2)
      await board.setProps({ passed: true })
      expect(board.findAll('button:enabled')).toHaveLength(0)
      board.unmount()
    })
  })
})

it('renders a reactive illustration for every scene, a distinct ending and local SVG ids', async () => {
  for (let i = 0; i < inn.stages.length; i++) {
    const props = initial(i, 'cet4', 'scene')
    const scene = mount(InnWorld, { props })
    const before = scene.html()
    const label = scene.get('[role=img]').attributes('aria-label')
    expect(scene.findAll('button')).toHaveLength(0)
    await scene.setProps({ selected: props.data.answer })
    expect(scene.html()).not.toBe(before)
    await scene.setProps({ passed: true })
    expect(scene.get('[role=img]').attributes('aria-label')).not.toBe(label)
    if (i === 4) {
      await scene.setProps({ ending: true })
      expect(scene.get('[role=img]').attributes('aria-label')).toContain('明信片')
    }
    const ids = scene.findAll('[id]').map((node) => node.attributes('id'))
    for (const use of scene.findAll('use')) expect(ids).toContain(use.attributes('href')?.slice(1))
    scene.unmount()
  }
})

it('replaces an empty slot with token one and restores it after clearing', async () => {
  const board = mount(InnWorld, { props: initial(2, 'cet4', 'play') })
  for (const id of [1, 0, 2, 3]) {
    await board.setProps({ selected: [id] })
    expect(board.findAll('.cloudinn-plug')).toHaveLength(1)
    expect(board.findAll('.cloudinn-empty')).toHaveLength(2)
    expect(board.find('.cloudinn-plug').text()).toBe(inn.stages[2].cet4.options[id])
    await board.setProps({ selected: [] })
    expect(board.findAll('.cloudinn-empty')).toHaveLength(3)
  }
  board.unmount()
})
