import { describe, expect, it, vi } from 'vitest'
import { mount } from '@vue/test-utils'
import { nextTick } from 'vue'
import MuseumWorld from '../../MuseumWorld.vue'
import { museum } from '../../museum'
import { matchesAnswer } from '../../progress'
import type { StageProps } from '../../stageKit'
import { exhibit, seasonId } from '../exhibits'

function at(index: number, book: StageProps['book']): StageProps {
  const stage = museum.stages[index]
  const data = stage[book]
  return {
    index,
    book,
    stage,
    data,
    mode: 'play',
    selected: [],
    errors: 0,
    total: museum.stages.length,
    passed: false,
    ending: false,
    order: data.options.map((_, i) => i).reverse()
  }
}

describe('月光博物馆', () => {
  for (const book of ['cet4', 'cet6'] as const) {
    museum.stages.forEach((stage, index) => {
      it(book + ' · ' + stage.title, async () => {
        const props = at(index, book)
        const { order, data } = props
        const scene = mount(MuseumWorld, { props: { ...props, mode: 'scene' } })
        const play = mount(MuseumWorld, { props })
        const buttons = play.findAll('[data-option-id]')
        const option = (id: number) => play.get('[data-option-id="' + id + '"]')
        expect(buttons.map((b) => Number(b.attributes('data-option-id')))).toEqual(order)
        expect(play.findAll('[data-submit]')).toHaveLength(1)
        const submit = play.get('[data-submit]')
        expect(submit.attributes('disabled')).toBeDefined()
        expect(scene.find('[data-option-id]').exists()).toBe(false)

        for (const id of order) {
          const button = option(id)
          expect(button.get('.mm-name').text()).toBe(data.options[id])
          expect(button.find('.mm-relic path').exists()).toBe(true)
          await button.trigger('click')
          expect(play.emitted('choose')?.slice(-1)).toEqual([[id]])
        }
        expect(play.emitted('submit')).toBeUndefined()
        await play.setProps({ selected: [order[0]] })
        await play.get('.mm-clear').trigger('click')
        expect(play.emitted('clear')).toHaveLength(1)
        await play.setProps({ selected: [] })

        const answer = stage.kind === 'multi' ? [...data.answer].reverse() : data.answer
        expect(matchesAnswer(stage, book, answer)).toBe(true)
        if (stage.kind === 'order')
          expect(matchesAnswer(stage, book, [...answer].reverse())).toBe(false)
        const sceneBefore = scene.html()
        for (let n = 0; n < answer.length; n++) {
          const selected = answer.slice(0, n + 1)
          await play.setProps({ selected })
          await scene.setProps({ selected })
          expect(option(answer[n]).attributes('aria-pressed')).toBe('true')
          expect(submit.attributes('disabled') === undefined).toBe(n === answer.length - 1)
          if (stage.kind === 'order') {
            expect(option(answer[n]).get('.mm-mark').text()).toBe(String(n + 1))
            expect(play.findAll('.mm-filled').map((b) => b.get('span').text())).toEqual(
              selected.map((id) => data.options[id])
            )
          }
        }
        expect(scene.html()).not.toBe(sceneBefore)
        const unused = order.find((id) => !answer.includes(id))!
        expect(option(unused).attributes('disabled') !== undefined).toBe(stage.kind !== 'pick')
        await submit.trigger('click')
        expect(play.emitted('submit')).toHaveLength(1)
        await play.setProps({ passed: true })
        await scene.setProps({ passed: true })
        expect(scene.find(index === 7 ? '.mm-bunny' : '.mm-seal').exists()).toBe(true)
        expect(buttons.every((b) => b.attributes('disabled') !== undefined)).toBe(true)
        expect(submit.attributes('disabled')).toBeDefined()
        expect(play.get('.mm-clear').attributes('disabled')).toBeDefined()
        play.unmount()
        scene.unmount()
      })
    })
  }
  it('发运单始终按选项内容展示箱号与线索', () => {
    for (const book of ['cet4', 'cet6'] as const) {
      const props = at(6, book)
      for (const id of props.order) {
        const text = props.data.options[id]
        expect('春夏秋冬'[seasonId(props, id)]).toBe(text[0])
        expect(exhibit(props, id)).toBe(text.includes('地址') ? 'ledger' : 'lid')
      }
    }
  })
  it('在同一放映架上反复插入、撤下和重排影板', async () => {
    const props = at(1, 'cet4')
    const scene = mount(MuseumWorld, { props: { ...props, mode: 'scene' } })
    for (const selected of [
      [2],
      [2, 0],
      [2, 0, 1],
      [2, 1],
      [2, 1, 3],
      [],
      [1],
      [1, 0],
      [1, 0, 2],
      [0, 2],
      [0, 2, 1]
    ]) {
      await scene.setProps({ selected })
      const panels = scene.findAll('.mm-insert .mm-relic')
      expect(panels).toHaveLength(selected.length)
      expect(scene.findAllComponents({ name: 'MuseumArtifact' }).map((a) => a.props('kind'))).toEqual(
        selected.map((id) => exhibit(props, id))
      )
    }
    scene.unmount()
  })
  it('预演按当前选择播放，修改立即中断', async () => {
    vi.useFakeTimers()
    const play = mount(MuseumWorld, { props: { ...at(7, 'cet4'), selected: [1, 0, 2] } })
    try {
      await play.get('.mm-tool').trigger('click')
      expect(play.get('.mm-option.mm-cue').attributes('data-option-id')).toBe('1')
      vi.advanceTimersByTime(1100)
      await nextTick()
      expect(play.get('.mm-option.mm-cue').attributes('data-option-id')).toBe('0')
      await play.setProps({ selected: [1, 2] })
      expect(play.find('.mm-cue').exists()).toBe(false)
      expect(vi.getTimerCount()).toBe(0)
    } finally {
      play.unmount()
      vi.useRealTimers()
    }
  })
})
