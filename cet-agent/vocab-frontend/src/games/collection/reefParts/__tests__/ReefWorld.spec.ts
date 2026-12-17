// @vitest-environment jsdom
import { describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'
import { h, nextTick, reactive } from 'vue'
import ReefWorld from '../../ReefWorld.vue'
import { moveTo, newRun, passedCount, submitAnswer } from '../../progress'
import { reef } from '../../reef'
import type { StageProps } from '../../stageKit'
import { shellPattern } from '../turtle'

describe.each(['cet4', 'cet6'] as const)('ReefWorld / %s', (book) => {
  it('renders shuffled, accessible controls and completes the seven stages with the game engine', async () => {
    const run = reactive(newRun(reef, book))
    for (const [index, stage] of reef.stages.entries()) {
      moveTo(reef, book, run, index)
      const data = stage[book]
      const turn = run.turns[index]
      turn.heard = true
      turn.shown = data.lines.length
      const order = data.options.map((_, i) => i).reverse()
      const inputs = (): StageProps => ({
        mode: 'scene',
        stage,
        book,
        index,
        data,
        total: reef.stages.length,
        order,
        selected: turn.selected,
        passed: turn.passed,
        errors: turn.errors,
        ending: run.ending
      })
      const wrapper = mount({
        render: () =>
          h('main', [
            h(ReefWorld, inputs()),
            h(ReefWorld, {
              ...inputs(),
              mode: 'play',
              onChoose: (id: number) => {
                if (turn.selected.includes(id))
                  turn.selected = turn.selected.filter((n) => n !== id)
                else if (stage.kind === 'pick') turn.selected = [id]
                else turn.selected.push(id)
              },
              onClear: () => {
                turn.selected = []
              },
              onSubmit: () => submitAnswer(reef, book, run)
            })
          ])
      })
      const all = () => wrapper.findAll('[data-option-id]')
      const option = (id: number) => wrapper.get('[data-option-id="' + id + '"]')
      const submit = () => wrapper.get('button[data-submit]')
      const disabled = () => submit().attributes('disabled') !== undefined
      const select = async (ids: number[]) => {
        for (const id of ids) await option(id).trigger('click')
      }
      expect(wrapper.findAll('[data-submit]')).toHaveLength(1)
      expect(wrapper.get('.reef-scene').find('canvas').exists()).toBe(true)
      expect(all().map((el) => Number(el.attributes('data-option-id')))).toEqual(order)
      for (const id of order) {
        expect(option(id).text()).toContain(data.options[id])
        expect(option(id).element.tagName).toBe('BUTTON')
      }
      expect(disabled()).toBe(true)
      const wrong =
        stage.kind === 'order'
          ? [...data.answer].reverse()
          : order.filter((id) => !data.answer.includes(id)).slice(0, data.answer.length)
      await select(wrong)
      expect(disabled()).toBe(false)
      await submit().trigger('click')
      expect(turn.errors).toBe(1)
      expect(turn.passed).toBe(false)
      if (stage.kind === 'pick') {
        await select(data.answer)
        expect(turn.selected).toEqual(data.answer)
      } else {
        const extra = order.find((id) => !wrong.includes(id))
        if (extra !== undefined) expect(option(extra).attributes('disabled')).toBeDefined()
        await wrapper.get('.reef-slot').trigger('click')
        expect(turn.selected).toEqual(wrong.slice(1))
        expect(disabled()).toBe(true)
      }
      await wrapper.get('.reef-reset').trigger('click')
      expect(turn.selected).toEqual([])
      expect(disabled()).toBe(true)
      const solution = stage.kind === 'multi' ? [...data.answer].reverse() : data.answer
      await select(solution)
      expect(turn.selected).toEqual(solution)
      expect(disabled()).toBe(false)
      for (const [i, id] of solution.entries()) {
        expect(option(id).attributes('aria-pressed')).toBe('true')
        if (stage.kind === 'order') expect(option(id).get('.reef-badge').text()).toBe(String(i + 1))
      }
      await submit().trigger('click')
      expect(turn.passed).toBe(true)
      expect(passedCount(run)).toBe(index + 1)
      expect(disabled()).toBe(true)
      expect(wrapper.findAll('button').every((el) => el.attributes('disabled') !== undefined)).toBe(
        true
      )
      if (index === 6) {
        run.ending = true
        await nextTick()
        expect(wrapper.get('.reef-scene').attributes('aria-label')).toContain('奖牌')
      }
      wrapper.unmount()
    }
    expect(run.completed).toBe(1)
  })
  it('keeps all candidates visually distinct and hides the mark until selection', () => {
    const patterns = reef.stages[0][book].options.map((_, id) => shellPattern(book === 'cet6', id))
    expect(new Set(patterns.map((p) => JSON.stringify(p))).size).toBe(patterns.length)
    expect(shellPattern(book === 'cet6', undefined).mark).toBe('unknown')
  })
})
