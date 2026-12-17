import { describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'
import { h, reactive } from 'vue'
import OrbitWorld from '../../OrbitWorld.vue'
import { orbit } from '../../orbit'
import { moveTo, newRun, submitAnswer, passedCount } from '../../progress'
import type { StageProps } from '../../stageKit'

const dispatches = {
  cet4: [[2], [3, 0, 1], [2, 3], [1], [2, 3, 1], [1, 3], [0], [1, 2], [2], [3, 2, 0]],
  cet6: [[0], [0, 3, 1], [0, 1], [3], [0, 3, 1], [0, 2], [3], [2, 4], [3], [2, 0, 3]]
}
describe.each(['cet4', 'cet6'] as const)('环月快递 · %s', (book) => {
  it('dispatches all ten stages with shuffled controls, retries, and a locked ending', async () => {
    const run = reactive(newRun(orbit, book))
    const world = mount({
      render() {
        const index = run.current
        const turn = run.turns[index]
        const stage = orbit.stages[index]
        const data = stage[book]
        const fields: Omit<StageProps, 'mode'> = {
          ...turn,
          book,
          stage,
          data,
          index,
          total: run.total,
          ending: run.ending
        }
        return h('div', [
          h(OrbitWorld, { ...fields, mode: 'scene' }),
          h(OrbitWorld, {
            ...fields,
            mode: 'play',
            onChoose(id: number) {
              if (turn.selected.includes(id)) turn.selected = turn.selected.filter((n) => n !== id)
              else if (stage.kind === 'pick') turn.selected = [id]
              else turn.selected.push(id)
            },
            onClear() {
              turn.selected = []
            },
            onSubmit() {
              submitAnswer(orbit, book, run)
            }
          })
        ])
      }
    })
    const item = (id: number) => world.get('[data-option-id="' + id + '"]')
    const send = () => world.get('[data-submit]')
    const scene = () => world.get('.orb-scene').html()
    const scenes = new Set<string>()
    for (const [index, ids] of dispatches[book].entries()) {
      moveTo(orbit, book, run, index)
      const stage = orbit.stages[index]
      const data = stage[book]
      const turn = run.turns[index]
      turn.order = data.options.map((_, i) => i).reverse()
      turn.heard = true
      turn.shown = data.lines.length
      await world.vm.$nextTick()
      const before = scene()
      scenes.add(before)
      expect(world.findAll('[data-submit]')).toHaveLength(1)
      expect(send().attributes('disabled')).toBeDefined()
      expect(
        world.findAll('[data-option-id]').map((el) => Number(el.attributes('data-option-id')))
      ).toEqual(turn.order)
      turn.order.forEach((id) => expect(item(id).text()).toContain(data.options[id]))
      const decoy = turn.order.find((id) => !ids.includes(id))!
      await item(decoy).trigger('click')
      expect(scene()).not.toEqual(before)
      expect(item(decoy).attributes('aria-pressed')).toBe('true')
      await item(decoy).trigger('click')
      expect(turn.selected).toEqual([])
      const wrong = stage.kind === 'order' ? [...ids].reverse() : [decoy, ...ids.slice(1)]
      for (const id of wrong) await item(id).trigger('click')
      await send().trigger('click')
      expect(turn.errors).toBe(1)
      expect(turn.passed).toBe(false)
      if (stage.kind !== 'pick') {
        expect(
          item(turn.order.find((id) => !wrong.includes(id))!).attributes('disabled')
        ).toBeDefined()
        await world.get('.orb-reset').trigger('click')
        expect(turn.selected).toEqual([])
      }
      const ordered = stage.kind === 'multi' ? [...ids].reverse() : ids
      for (const id of ordered) await item(id).trigger('click')
      expect(turn.selected).toEqual(ordered)
      expect(world.findAll('.orb-dock').map((dock) => dock.findAll('span').at(-1)?.text())).toEqual(
        ordered.map((id) => data.options[id])
      )
      expect(send().attributes('disabled')).toBeUndefined()
      const pending = scene()
      await send().trigger('click')
      expect(turn.passed).toBe(true)
      expect(scene()).not.toEqual(pending)
      expect(world.findAll('[data-option-id]:enabled')).toHaveLength(0)
      expect(send().attributes('disabled')).toBeDefined()
      expect(world.get('.orb-reset').attributes('disabled')).toBeDefined()
    }
    expect(scenes.size).toBe(10)
    expect(run.completed).toBe(1)
    expect(passedCount(run)).toBe(10)
    run.ending = true
    await world.vm.$nextTick()
    expect(world.find('.orb-melody').exists()).toBe(true)
    expect(world.find('.orb-reply').exists()).toBe(true)
    // The shared engine can reopen the ending from an earlier solved stage.
    moveTo(orbit, book, run, 7)
    run.ending = true
    await world.vm.$nextTick()
    expect(world.find('.orb-melody').exists()).toBe(true)
    expect(world.find('.orb-postmark').exists()).toBe(false)
    expect(world.find('.orb-reply').exists()).toBe(true)
    world.unmount()
  })
})
