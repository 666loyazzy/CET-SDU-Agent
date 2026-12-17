import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import GamesView from '@/views/GamesView.vue'
import { saveSharedWord } from '@/api/savedWords'
import {
  dueNotes,
  readJourney,
  solvedCount,
  wins,
  startJourney,
  visit,
  submit,
  noteWord,
  prepare,
  saveJourney
} from '@/games/fogHarbor/journey'
import { investigation } from '@/games/fogHarbor/investigation'
import { broadcasts } from '@/games/fogHarbor/broadcasts'
import { answerOf, chapterCount } from '@/games/fogHarbor/missions'

vi.mock('@/api/savedWords', () => ({
  fetchSavedWords: vi.fn().mockResolvedValue([]),
  saveSharedWord: vi.fn().mockResolvedValue({ already_saved: false })
}))
beforeEach(() => {
  vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue(null)
  vi.spyOn(HTMLMediaElement.prototype, 'pause').mockImplementation(() => {})
  vi.stubGlobal('matchMedia', () => ({ matches: true }))
})
const open = () => mount(GamesView, { props: { gameId: 'harbor' }, attachTo: document.body })
let wrapper: ReturnType<typeof open> | undefined
function button(name: string) {
  const el = wrapper!
    .findAll('button')
    .find(
      (btn) =>
        btn.text() === name ||
        (btn.classes().includes('wharf-secondary') && btn.text().endsWith('＋' + name))
    )
  if (!el) throw new Error('Missing button ' + name)
  return el
}
const click = (name: string) => button(name).trigger('click')
afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  localStorage.clear()
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
  vi.clearAllMocks()
})
describe('Fog Harbor', () => {
  it('keeps two games, restores the current clue per level and only saves requested words', async () => {
    wrapper = open()
    expect(wrapper.findAll('#fog-menu button')).toHaveLength(2)
    expect(wrapper.findAll('.wharf-steps button')).toHaveLength(6)
    expect(wrapper.findAll('.wharf-steps button:disabled')).toHaveLength(5)
    await click('label')
    expect(wrapper.get('.wharf-meaning').text()).toContain('标签')
    expect(saveSharedWord).not.toHaveBeenCalled()
    await click('加入生词本')
    await flushPromises()
    expect(saveSharedWord).toHaveBeenCalledWith(
      expect.objectContaining({
        level: 'cet4',
        word: 'label',
        meaning: '标签',
        example: expect.stringContaining('blue label')
      })
    )
    await click('Noah')
    await click('蓝牌 · 铜锁')
    expect(wrapper.text()).toContain('电缆')
    await click('蓝牌 · 银锁')
    expect(wins(readJourney('cet4')!)).toEqual([false, false])
    await click('继续调查')
    await click('雨渍小票')
    expect(wrapper.find('.wharf-path').exists()).toBe(false)
    await click('收银员的便签')
    await click('排练室')
    await click('CET-6')
    expect(wrapper.get('.wharf-english').text()).toContain('identical')
    await click('Noah')
    await click('CET-4')
    expect(wrapper.text()).toContain('雨渍小票')
    await click('咖啡店')
    await click('寄存处')
    await click('确认顺序')
    expect(solvedCount(readJourney('cet4')!.trails[0])).toBe(2)
    expect(readJourney('cet6')!.notes).toEqual([])
    await wrapper.get('.wharf-steps button').trigger('click')
    expect(wrapper.text()).toContain('侧袋里却只剩')
    await click('继续调查')
    expect(solvedCount(readJourney('cet4')!.trails[0])).toBe(2)
    await click('重玩本关')
    await click('重新开始')
    expect(wrapper.text()).toContain('red label')
    expect(readJourney('cet4')!.notes[0].word).toBe('label')
  })
  it('resets playback per message, supports assisted play and honors different ferry times', async () => {
    wrapper = open()
    await wrapper.get('#fog-menu button:last-child').trigger('click')
    const audio = wrapper.get('audio')
    await audio.trigger('playing')
    expect(wrapper.find('.wharf-clock').exists()).toBe(false)
    await audio.trigger('ended')
    await click('+5 分')
    await click('确认时间')
    expect(wrapper.text()).toContain('设置早了')
    await click('+5 分')
    await click('确认时间')
    await click('接收下一段')
    expect(HTMLMediaElement.prototype.pause).toHaveBeenCalled()
    expect(wrapper.find('.wharf-options').exists()).toBe(false)
    expect(wrapper.get('audio').attributes('src')).toContain('cet4-pier')
    await wrapper.get('audio').trigger('error')
    expect(wrapper.text()).toContain('暂时无法播放')
    await click('4 号码头')
    expect(solvedCount(readJourney('cet4')!.trails[1])).toBe(2)
    await click('CET-6')
    await wrapper.get('#fog-menu button:last-child').trigger('click')
    await click('查看英文原文')
    await click('+5 分')
    await click('确认时间')
    expect(readJourney('cet6')!.trails[1].steps[0]).toMatchObject({ solved: true, assisted: true })
    await click('重玩本关')
    await click('重新开始')
    expect(wrapper.find('.wharf-clock').exists()).toBe(false)
    expect(wrapper.text()).toContain('离港时间')
  })
  it.each([2, 'review', 'final'])(
    'moves the old %s save to the expanded missions without losing vocabulary',
    async (page) => {
      localStorage.setItem(
        'cet-fog-harbor-v1-cet4',
        JSON.stringify({
          round: 3,
          page,
          detective: { found: true, alternate: true },
          radio: { result: 'ok', tries: 1 },
          notes: [{ word: 'repair', example: 'We need to repair the circuit.', gap: ['adjust'] }]
        })
      )
      wrapper = open()
      expect(wrapper.text()).toContain('第 3 轮')
      expect(wrapper.text()).toContain('侧袋里的小票')
      await click('雨渍小票')
      const migrated = readJourney('cet4')!
      expect(migrated.trails.map(solvedCount)).toEqual([1, 1])
      expect(migrated.notes).toEqual([
        { word: 'repair', example: 'We need to repair the circuit.', remaining: 2 }
      ])
      expect(migrated.trails[0].steps[1].source).toBe(1)
      expect(migrated).not.toHaveProperty('stage')
    }
  )
  it('finishes both paths for either level and both rotations with a single credit per solved chapter', () => {
    const clips = new Set<string>()
    for (const book of ['cet4', 'cet6'] as const) {
      let game = startJourney()
      for (const alt of [false, true]) {
        noteWord(game.notes, 'handle', 'a handle')
        const series = [investigation(book, alt), broadcasts(book, alt)] as const
        for (const id of [0, 1] as const) {
          const trail = game.trails[id]
          expect(trail.alternate).toBe(alt)
          visit(trail, 4)
          expect(trail.index).toBe(0)
          const missions = series[id]
          expect(missions).toHaveLength(chapterCount)
          missions.forEach((m, i) => {
            if ('recording' in m) clips.add(m.recording)
            visit(trail, i)
            const s = trail.steps[i]
            prepare(s, m.puzzle)
            s.input = answerOf(m.puzzle)
            if (m.puzzle.kind === 'select') expect(m.puzzle.options[s.input[0]]).toBeTruthy()
            submit(game, s, m.puzzle)
            submit(game, s, m.puzzle)
            expect(solvedCount(trail)).toBe(i + 1)
            if (id === 0) expect(dueNotes(game.notes)).toHaveLength(i >= 2 ? 1 : 0)
          })
        }
        expect(wins(game)).toEqual([true, true])
        game.page = 'final'
        saveJourney(book, game)
        expect(readJourney(book)).toEqual(game)
        game = startJourney(game)
      }
    }
    expect(clips.size).toBe(12)
  })
  it('unlocks the encore on the twelfth decision and starts a different round', async () => {
    const game = startJourney()
    game.trails[0].steps = Array.from({ length: 6 }, () => ({
      ...game.trails[0].steps[0],
      solved: true
    }))
    game.trails[1].steps = Array.from({ length: 6 }, (_, i) => ({
      ...game.trails[1].steps[0],
      solved: i < 5,
      heard: true
    }))
    game.trails[1].index = 5
    game.page = 1
    saveJourney('cet4', game)
    wrapper = open()
    await wrapper.get('.wharf-options button:nth-child(1)').trigger('click')
    const select = async (text: string) => {
      const item = wrapper!.findAll('.wharf-options button').find((el) => el.text().endsWith(text))!
      await item.trigger('click')
    }
    await click('重排 · 1 / 3')
    for (const name of ['海浪声', '蓝灯', '钟声']) await select(name)
    await click('确认顺序')
    await click('去听返场曲')
    expect(wrapper.text()).toContain('完美演出')
    await click('再玩一轮')
    expect(wrapper.text()).toContain('red label')
    expect(readJourney('cet4')!.trails.map(solvedCount)).toEqual([0, 0])
  })
})
