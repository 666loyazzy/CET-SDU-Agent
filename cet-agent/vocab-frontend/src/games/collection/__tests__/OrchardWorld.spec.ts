import { describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'
import { defineComponent, h, ref } from 'vue'
import { orchard } from '../orchard'
import OrchardWorld from '../OrchardWorld.vue'
import { newTurn, submitAnswer, newRun } from '../progress'
import type { StageProps } from '../stageKit'

function mountWorld(book: StageProps['book'], index: number) {
  const stage = orchard.stages[index]
  const data = stage[book]
  const run = ref(newRun(orchard, book))
  run.value.current = index
  run.value.turns = orchard.stages.map((s) => newTurn(s, book))
  const turn = run.value.turns[index]
  turn.order = [3, 1, 0, 2]
  turn.heard = true
  turn.shown = data.lines.length
  // Host owns selection and validation, both instances observe the same turn.
  const page = mount(
    defineComponent({
      setup() {
        return () => {
          const bindings = {
            book,
            index,
            total: orchard.stages.length,
            data,
            stage,
            ending: run.value.ending,
            selected: turn.selected,
            order: turn.order,
            errors: turn.errors,
            passed: turn.passed
          }
          return h('main', [
            h(OrchardWorld, { ...bindings, mode: 'scene' }),
            h(OrchardWorld, {
              ...bindings,
              mode: 'play',
              onChoose(id: number) {
                if (turn.selected.includes(id))
                  turn.selected = turn.selected.filter((n) => n !== id)
                else if (stage.kind === 'pick') turn.selected = [id]
                else if (turn.selected.length < data.answer.length) turn.selected.push(id)
              },
              onClear() {
                turn.selected = []
              },
              onSubmit() {
                submitAnswer(orchard, book, run.value)
              }
            })
          ])
        }
      }
    })
  )
  const option = (id: number) => page.get<HTMLButtonElement>('[data-option-id="' + id + '"]')
  const submit = page.get<HTMLButtonElement>('[data-submit]')
  return { page, turn, option, submit, data, stage }
}

for (const book of ['cet4', 'cet6'] as const) {
  describe('落日果篮铺 ' + book, () => {
    orchard.stages.forEach((s, index) => {
      it(s.title + ' 支持重选、提交、场景反馈和通关锁定', async () => {
        const { page, turn, option, submit, data, stage } = mountWorld(book, index)
        expect(page.findAll('[data-submit]')).toHaveLength(1)
        expect(
          page.findAll('[data-option-id]').map((b) => Number(b.attributes('data-option-id')))
        ).toEqual(turn.order)
        for (const id of turn.order) expect(option(id).text()).toContain(data.options[id])
        expect(submit.element.disabled).toBe(true)
        const before = page.get('[role="img"]').attributes('aria-label')
        const wrong = turn.order.find((n) => !data.answer.includes(n))!
        await option(wrong).trigger('click')
        expect(option(wrong).attributes('aria-pressed')).toBe('true')
        await page.get('.orch-picked button').trigger('click')
        expect(turn.selected).toEqual([])
        const invalid =
          stage.kind === 'order' ? [...data.answer].reverse() : [wrong, ...data.answer.slice(1)]
        for (const id of invalid) await option(id).trigger('click')
        expect(submit.element.disabled).toBe(false)
        await submit.trigger('click')
        expect(turn.errors).toBe(1)
        expect(turn.passed).toBe(false)
        expect(option(data.answer[0]).element.disabled).toBe(stage.kind === 'multi')
        if (stage.kind !== 'pick') {
          await page.get('.orch-clear').trigger('click')
          expect(turn.selected).toEqual([])
          expect(submit.element.disabled).toBe(true)
        }
        const valid = stage.kind === 'multi' ? [...data.answer].reverse() : data.answer
        for (const id of valid) await option(id).trigger('click')
        expect(turn.selected).toEqual(valid)
        expect(page.findAll('.orch-picked button').map((b) => b.attributes('aria-label'))).toEqual(
          valid.map((id) => '移除' + data.options[id])
        )
        if (stage.kind === 'order')
          expect(page.findAll('.orch-picked b').map((b) => b.text())).toEqual(['1', '2', '3'])
        await submit.trigger('click')
        expect(turn.passed).toBe(true)
        expect(page.get('[role="img"]').attributes('aria-label')).not.toEqual(before)
        expect(page.findAll('button').every((b) => b.element.disabled)).toBe(true)
        page.unmount()
      })
    })
  })
}

it('拖进果篮只放入本轮拖动的货物', async () => {
  const { page, turn, option } = mountWorld('cet4', 0)
  const dataTransfer = { setData() {} }
  const basket = page.get('.orch-dock')
  await basket.trigger('drop')
  expect(turn.selected).toEqual([])
  await option(2).trigger('dragstart', { dataTransfer })
  await basket.trigger('drop')
  await basket.trigger('drop')
  expect(turn.selected).toEqual([2])
  await option(1).trigger('dragstart', { dataTransfer })
  await option(1).trigger('dragend')
  await basket.trigger('drop')
  expect(turn.selected).toEqual([2])
  page.unmount()
})
