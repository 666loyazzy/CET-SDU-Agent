import { describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'
import { defineComponent, h, ref } from 'vue'
import RailWorld from '../../RailWorld.vue'
import { rail } from '../../rail'
import { newRun, newTurn, submitAnswer } from '../../progress'
import type { StageProps } from '../../stageKit'

// Both instances receive the same state, as they do on the adventure page.
function board(index: number, book: StageProps['book']) {
  const stage = rail.stages[index]!
  const data = stage[book]
  const run = ref(newRun(rail, book))
  const turn = ref(newTurn(stage, book))
  turn.value.order = data.options.map((_, i) => i).reverse()
  turn.value.heard = true
  turn.value.shown = data.lines.length
  run.value.current = index
  run.value.turns[index] = turn.value
  const choose = (id: number) => {
    const t = turn.value
    if (t.selected.includes(id)) t.selected = t.selected.filter((n) => n !== id)
    else if (stage.kind === 'pick') t.selected = [id]
    else t.selected.push(id)
  }
  const root = mount(
    defineComponent({
      setup() {
        const binding = (mode: StageProps['mode']): StageProps => ({
          mode,
          index,
          stage,
          data,
          book,
          total: rail.stages.length,
          ending: run.value.ending,
          ...turn.value
        })
        return () =>
          h('div', [
            h(RailWorld, binding('scene')),
            h(RailWorld, {
              ...binding('play'),
              onChoose: choose,
              onClear: () => (turn.value.selected = []),
              onSubmit: () => submitAnswer(rail, book, run.value)
            })
          ])
      }
    })
  )
  const option = (id: number) => root.get<HTMLButtonElement>('[data-option-id="' + id + '"]')
  const submit = root.get<HTMLButtonElement>('[data-submit]')
  const clear = root.get<HTMLButtonElement>('.rail-reset')
  return { root, run, turn, option, submit, clear }
}

describe.each(['cet4', 'cet6'] as const)('雪国邮列 · %s', (book) => {
  rail.stages.forEach((stage, index) => {
    it(stage.title + ' 支持打乱、修改、判题、锁定与场景反馈', async () => {
      const { root, turn, option, submit, clear } = board(index, book)
      const { answer, options } = stage[book]
      const wrong = turn.value.order.find((id) => !answer.includes(id))!
      const picture = root.get('svg[role="img"]')
      const initial = picture.html()
      expect(root.findAll('[data-submit]')).toHaveLength(1)
      expect(submit.element.disabled).toBe(true)
      expect(clear.element.disabled).toBe(true)
      expect(
        root.findAll('button[data-option-id]').map((el) => Number(el.attributes('data-option-id')))
      ).toEqual(turn.value.order)
      for (const id of turn.value.order) {
        expect(option(id).text()).toContain(options[id])
        expect(option(id).element.disabled).toBe(false)
        expect(option(id).attributes('aria-pressed')).toBe('false')
      }
      // Try a legal but wrong selection. The world must not pre-judge the choice.
      await option(wrong).trigger('click')
      expect(option(wrong).attributes('aria-pressed')).toBe('true')
      expect(picture.html()).not.toEqual(initial)
      for (const id of answer.slice(1)) {
        expect(submit.element.disabled).toBe(true)
        await option(id).trigger('click')
      }
      expect(submit.element.disabled).toBe(false)
      expect(option(answer[0]!).element.disabled).toBe(stage.kind !== 'pick')
      await submit.trigger('click')
      expect(turn.value.errors).toBe(1)
      expect(turn.value.passed).toBe(false)
      if (stage.kind === 'pick') {
        await option(answer[0]!).trigger('click')
        expect(turn.value.selected).toEqual(answer)
      } else {
        await option(wrong).trigger('click')
        expect(option(answer[0]!).element.disabled).toBe(false)
        expect(submit.element.disabled).toBe(true)
      }
      await clear.trigger('click')
      expect(turn.value.selected).toEqual([])
      expect(submit.element.disabled).toBe(true)
      const solution = stage.kind === 'multi' ? [...answer].reverse() : answer
      for (const [rank, id] of solution.entries()) {
        await option(id).trigger('click')
        expect(option(id).attributes('aria-pressed')).toBe('true')
        if (stage.kind === 'order')
          expect(option(id).get('.rail-rank').text()).toBe(String(rank + 1))
      }
      const preview = picture.html()
      await submit.trigger('click')
      expect(turn.value.passed).toBe(true)
      expect(picture.html()).not.toEqual(preview)
      expect(submit.element.disabled).toBe(true)
      expect(clear.element.disabled).toBe(true)
      for (const id of turn.value.order) expect(option(id).element.disabled).toBe(true)
      root.unmount()
    })
  })
})

it('收尾时显示银雪花合照，场景中没有隐藏提交按钮', () => {
  const stage = rail.stages[6]!
  const wrapper = mount(RailWorld, {
    props: {
      mode: 'scene',
      book: 'cet4',
      index: 6,
      total: 7,
      stage,
      data: stage.cet4,
      order: [3, 0, 1, 2],
      selected: stage.cet4.answer,
      errors: 0,
      passed: true,
      ending: true
    }
  })
  expect(wrapper.find('.rail-photo').exists()).toBe(true)
  expect(wrapper.find('button').exists()).toBe(false)
  wrapper.unmount()
})
