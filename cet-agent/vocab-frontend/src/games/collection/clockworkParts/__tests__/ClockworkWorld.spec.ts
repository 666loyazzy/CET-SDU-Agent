import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import ClockworkWorld from '../../ClockworkWorld.vue'
import { clockwork } from '../../clockwork'
import { matchesAnswer, moveTo, newRun, submitAnswer } from '../../progress'
import type { StageProps } from '../../stageKit'

for (const book of ['cet4', 'cet6'] as const) {
  describe('发条城 ' + book, () => {
    it.each(clockwork.stages.map((stage, index) => ({ stage, index, title: stage.title })))(
      '$title — 错选、复位、通关与锁定',
      async ({ stage, index }) => {
        const run = newRun(clockwork, book)
        for (let i = 0; i < index; i++) {
          run.turns[i].passed = true
          moveTo(clockwork, book, run, i + 1)
        }
        const turn = run.turns[index]
        const data = stage[book]
        turn.order = data.options.map((_, i) => i).reverse()
        turn.heard = true
        turn.shown = data.lines.length
        const props: StageProps = {
          book,
          index,
          data,
          stage,
          order: turn.order,
          total: clockwork.stages.length,
          mode: 'play',
          passed: false,
          errors: 0,
          selected: [],
          ending: false
        }
        const play = mount(ClockworkWorld, { props })
        const scene = mount(ClockworkWorld, { props: { ...props, mode: 'scene' } })
        const submit = () => play.get<HTMLButtonElement>('[data-submit]')
        const clear = () => play.get<HTMLButtonElement>('.cw-clear')
        const option = (id: number) => play.get<HTMLButtonElement>('[data-option-id="' + id + '"]')
        const sync = async () => {
          const state = { selected: [...turn.selected], passed: turn.passed, errors: turn.errors }
          await play.setProps(state)
          await scene.setProps(state)
        }
        const press = async (id: number) => {
          const button = option(id)
          expect(button.element.disabled).toBe(false)
          await button.trigger('click')
          expect(play.emitted('choose')?.at(-1)).toEqual([id])
          if (turn.selected.includes(id)) turn.selected = turn.selected.filter((n) => n !== id)
          else if (stage.kind === 'pick') turn.selected = [id]
          else turn.selected.push(id)
          await sync()
          expect(option(id).attributes('aria-pressed')).toBe(String(turn.selected.includes(id)))
          expect(submit().element.disabled).toBe(turn.selected.length !== data.answer.length)
        }
        expect(scene.find('button').exists()).toBe(false)
        expect(scene.get('svg').attributes('aria-label')).toContain(stage.title)
        expect(
          play.findAll('[data-option-id]').map((el) => Number(el.attributes('data-option-id')))
        ).toEqual(turn.order)
        for (const id of turn.order) expect(option(id).text()).toContain(data.options[id])
        expect(play.findAll('[data-submit]')).toHaveLength(1)
        expect(submit().element.disabled).toBe(true)
        expect(clear().element.disabled).toBe(true)
        const incorrect =
          stage.kind === 'order'
            ? [...data.answer].reverse()
            : turn.order.filter((id) => !data.answer.includes(id)).slice(0, data.answer.length)
        expect(matchesAnswer(stage, book, incorrect)).toBe(false)
        for (const id of incorrect) await press(id)
        if (stage.kind === 'pick') {
          await press(data.answer[0])
          expect(turn.selected).toEqual(data.answer)
          await press(incorrect[0])
        } else {
          for (const id of turn.order.filter((n) => !incorrect.includes(n)))
            expect(option(id).element.disabled).toBe(true)
        }
        await submit().trigger('click')
        expect(play.emitted('submit')).toHaveLength(1)
        submitAnswer(clockwork, book, run)
        expect(turn.errors).toBe(1)
        await sync()
        if (stage.kind !== 'pick') {
          await play.get('[data-remove-id="' + incorrect[0] + '"]').trigger('click')
          expect(play.emitted('choose')?.at(-1)).toEqual([incorrect[0]])
          turn.selected = turn.selected.slice(1)
          await sync()
        } else {
          await press(incorrect[0])
        }
        expect(turn.selected).toEqual(incorrect.slice(1))
        if (!turn.selected.length) await press(incorrect[0])
        await clear().trigger('click')
        expect(play.emitted('clear')).toHaveLength(1)
        turn.selected = []
        await sync()
        const solution = stage.kind === 'multi' ? [...data.answer].reverse() : data.answer
        for (const id of solution) await press(id)
        if (index === 2)
          expect(scene.get('.cw-glyph').attributes('transform')).toContain('translate(0 -28)')
        if (index === 8) expect(scene.get('.cw-glyph').attributes('transform')).toBe('scale(.64)')
        if (stage.kind === 'order')
          expect(play.findAll('.cw-memory').map((el) => el.text())).toEqual(
            solution.map((id) => data.options[id])
          )
        await submit().trigger('click')
        expect(play.emitted('submit')).toHaveLength(2)
        submitAnswer(clockwork, book, run)
        await sync()
        expect(turn.passed).toBe(true)
        expect(play.findAll('button').every((b) => b.element.disabled)).toBe(true)
        expect(scene.get('svg').classes()).toContain('cw-solved')
        if (index === run.total - 1) {
          await scene.setProps({ ending: true })
          expect(scene.get('svg').attributes('aria-label')).toContain('诺拉')
        }
        play.unmount()
        scene.unmount()
      }
    )
  })
}
