import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import NewsWorld from '../NewsWorld.vue'
import { news } from '../news'
import { moveTo, newRun, submitAnswer } from '../progress'
import type { StageProps } from '../stageKit'

describe.each(['cet4', 'cet6'] as const)('零点编辑部 %s', (book) => {
  it('plays all eight desks against the real run, including edits, retries and the ending', async () => {
    const run = newRun(news, book)
    const scenes = new Set<string>()
    for (const [index, stage] of news.stages.entries()) {
      moveTo(news, book, run, index)
      const turn = run.turns[index]
      const data = stage[book]
      turn.shown = data.lines.length
      turn.heard = true
      const props: StageProps = {
        index,
        book,
        stage,
        data,
        total: run.total,
        mode: 'play',
        passed: false,
        ending: false,
        errors: 0,
        order: [...data.options.keys()].reverse(),
        selected: []
      }
      const board = mount(NewsWorld, { props })
      const scene = mount(NewsWorld, { props: { ...props, mode: 'scene' } })
      scenes.add(scene.get('[role="img"]').attributes('aria-label') ?? '')
      expect(scene.find('button').exists()).toBe(false)
      const choices = board.findAll<HTMLButtonElement>('[data-option-id]')
      expect(choices.map((b) => Number(b.attributes('data-option-id')))).toEqual(props.order)
      choices.forEach((b, pos) => expect(b.text()).toContain(data.options[props.order[pos]]))
      expect(board.findAll('[data-submit]')).toHaveLength(1)
      const send = board.get<HTMLButtonElement>('[data-submit]')
      const option = (id: number) => board.get<HTMLButtonElement>('[data-option-id="' + id + '"]')
      const choose = async (id: number) => {
        const item = option(id)
        expect(item.element.disabled).toBe(false)
        await item.trigger('click')
        expect(board.emitted('choose')?.at(-1)).toEqual([id])
        turn.selected =
          stage.kind === 'pick'
            ? [id]
            : turn.selected.includes(id)
              ? turn.selected.filter((n) => n !== id)
              : [...turn.selected, id]
        const next = { selected: turn.selected }
        await board.setProps(next)
        await scene.setProps(next)
        expect(item.attributes('aria-pressed')).toBe(String(turn.selected.includes(id)))
        expect(send.element.disabled).toBe(turn.selected.length !== data.answer.length)
      }
      const clear = async () => {
        await board.get('.nn-reset').trigger('click')
        expect(board.emitted('clear')).toBeTruthy()
        turn.selected = []
        await board.setProps({ selected: [] })
        expect(send.element.disabled).toBe(true)
      }
      expect(send.element.disabled).toBe(true)
      await choose(0)
      if (stage.kind === 'pick') await choose(1)
      else {
        await choose(0)
        expect(turn.selected).toHaveLength(0)
        await choose(1)
      }
      await clear()
      const wrong = [...data.answer]
      if (stage.kind === 'order') wrong.reverse()
      else wrong[0] = props.order.find((id) => !wrong.includes(id))!
      for (const id of wrong) await choose(id)
      await send.trigger('click')
      expect(board.emitted('submit')).toHaveLength(1)
      submitAnswer(news, book, run)
      expect(turn.errors).toBe(1)
      await board.setProps({ errors: turn.errors })
      await clear()
      const chosen = stage.kind === 'multi' ? [...data.answer].reverse() : data.answer
      for (const id of chosen) await choose(id)
      choices.forEach((item) => {
        const id = Number(item.attributes('data-option-id'))
        expect(item.element.disabled).toBe(stage.kind !== 'pick' && !chosen.includes(id))
      })
      if (stage.kind === 'order')
        expect(board.findAll('.nn-slots span').map((b) => b.text())).toEqual(
          chosen.map((id, n) => String(n + 1) + data.options[id])
        )
      if (index === 3)
        expect(board.findAll('.nn-seats i')).toHaveLength(parseInt(data.options[chosen[0]], 10))
      if (index === 7)
        expect(board.get('.nn-meter').text()).toContain(book === 'cet4' ? '30 秒' : '35 秒')
      await send.trigger('click')
      expect(board.emitted('submit')).toHaveLength(2)
      submitAnswer(news, book, run)
      expect(turn.passed).toBe(true)
      await board.setProps({ passed: true })
      expect(board.findAll<HTMLButtonElement>('button').every((b) => b.element.disabled)).toBe(true)
      await scene.setProps({ passed: true })
      expect(scene.get('svg').classes()).toContain('nn-good')
      if (index === 7) {
        expect(scene.text()).toContain('ON AIR')
        await scene.setProps({ ending: true })
        expect(scene.get('[role="img"]').attributes('aria-label')).toContain('阅览车')
      }
      board.unmount()
      scene.unmount()
    }
    expect(scenes.size).toBe(8)
    expect(run.completed).toBe(1)
  })
})
