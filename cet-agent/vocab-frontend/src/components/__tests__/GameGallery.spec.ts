import { flushPromises, mount } from '@vue/test-utils'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import GamesView from '@/views/GamesView.vue'
import { library, settings } from '@/games/collection/catalog'
import { saveSharedWord } from '@/api/savedWords'
import {
  moveTo,
  addTerm,
  newRun,
  passedCount,
  loadRun,
  saveRun,
  submitAnswer,
  libraryProgress,
  matchesAnswer
} from '@/games/collection/progress'
import { worldFor } from '@/games/collection/worlds'
import { reviewGap } from '@/utils/practiceReview'

vi.mock('@/api/savedWords', () => ({
  fetchSavedWords: vi.fn().mockResolvedValue([]),
  saveSharedWord: vi.fn().mockResolvedValue({ already_saved: false })
}))
const clips = import.meta.glob('../../games/collection/audio/*.m4a', { query: '?url' })
const levels = ['cet4', 'cet6'] as const
const open = (gameId = '') => mount(GamesView, { props: { gameId }, attachTo: document.body })
let wrapper: ReturnType<typeof open> | undefined
beforeEach(() => {
  vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue(null)
  vi.spyOn(HTMLMediaElement.prototype, 'pause').mockImplementation(() => {})
  vi.stubGlobal('matchMedia', () => ({ matches: true }))
})
afterEach(() => {
  wrapper?.unmount()
  wrapper = undefined
  localStorage.clear()
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
  vi.clearAllMocks()
})
describe('story arcade', () => {
  it('offers each world once, keeps the original game and filters by difficulty', async () => {
    wrapper = open()
    expect(new Set(library.map((g) => g.id)).size).toBe(10)
    expect(wrapper.findAll('.atlas-game')).toHaveLength(11)
    expect(wrapper.find('a[href="#/games/harbor"]').exists()).toBe(true)
    const controls = wrapper.findAll('.atlas-filters button')
    for (const [index, count] of [
      [1, 3],
      [2, 5],
      [3, 3],
      [0, 11]
    ]) {
      await controls[index].trigger('click')
      expect(wrapper.findAll('.atlas-game')).toHaveLength(count)
    }
  })
  it('uses a dedicated board, local recordings and clickable English keywords for both levels', () => {
    const audio: string[] = []
    for (const game of library) {
      expect(worldFor(game.id), game.id).toBeDefined()
      expect(settings[game.id].prize).toBeTruthy()
      expect(new Set(game.stages.map((s) => s.mode)).size).toBe(2)
      for (const [index, stage] of game.stages.entries()) {
        expect(stage.cet4.lines).not.toEqual(stage.cet6.lines)
        for (const book of levels) {
          const data = stage[book]
          if (stage.mode === 'listen')
            audio.push(
              '../../games/collection/audio/' + book + '-' + game.id + '-' + (index + 1) + '.m4a'
            )
          const tokens = data.lines
            .join(' ')
            .toLowerCase()
            .split(/[^a-z]+/)
          expect(Object.keys(data.words).length).toBeGreaterThan(0)
          for (const word of Object.keys(data.words)) expect(tokens, word).toContain(word)
          expect(new Set(data.options).size).toBe(data.options.length)
          expect(data.answer.every((i) => Number.isInteger(i) && data.options[i])).toBe(true)
          expect(data.answer.length).toBeGreaterThan(0)
          expect(matchesAnswer(stage, book, data.answer)).toBe(true)
          if (stage.kind !== 'pick') {
            expect(matchesAnswer(stage, book, [...data.answer].reverse())).toBe(
              stage.kind === 'multi'
            )
            expect(
              matchesAnswer(
                stage,
                book,
                data.answer.map(() => data.answer[0])
              )
            ).toBe(false)
          }
        }
      }
    }
    expect(Object.keys(clips).sort()).toEqual(audio.sort())
  })
  it('saves every mission, enforces the gates and preserves achievements across replays', () => {
    for (const book of levels) {
      for (const game of library) {
        const run = newRun(game, book)
        moveTo(game, book, run, 1)
        expect(run.current).toBe(0)
        addTerm(run, 'guest', '客人', 'One guest.')
        for (const [i, stage] of game.stages.entries()) {
          moveTo(game, book, run, i)
          const turn = run.turns[i],
            data = stage[book]
          turn.selected = [...data.answer]
          submitAnswer(game, book, run)
          expect(turn.passed).toBe(false)
          if (stage.mode === 'listen') turn.heard = true
          else turn.shown = data.lines.length
          submitAnswer(game, book, run)
          submitAnswer(game, book, run)
          expect(run.terms[0].due).toBe(Math.max(0, reviewGap - i - 1))
          expect(passedCount(run)).toBe(i + 1)
          expect(saveRun(book, game.id, run)).toBe(true)
          expect(loadRun(book, game)).toEqual(run)
        }
        expect(run.completed).toBe(1)
        expect(newRun(game, book, run)).toMatchObject({
          rounds: 2,
          completed: 1,
          current: 0,
          terms: run.terms
        })
        if (book === 'cet4') expect(loadRun('cet6', game)).toBeNull()
      }
      expect(libraryProgress(book, library)).toMatchObject({ finished: 10, passed: 71 })
    }
  })
  it('restores partial reading, adds words only by request and handles a damaged save', async () => {
    localStorage.setItem('cet-adventures-v1-cet4-inn', '{"current":12}')
    wrapper = open('inn')
    await wrapper.get('.wharf-word').trigger('click')
    expect(wrapper.get('.wharf-meaning').text()).toContain('日落')
    expect(saveSharedWord).not.toHaveBeenCalled()
    await wrapper.findAll('.wharf-meaning button')[1].trigger('click')
    await flushPromises()
    expect(saveSharedWord).toHaveBeenCalledWith(
      expect.objectContaining({ word: 'sunset', level: 'cet4', meaning: '日落' })
    )
    await wrapper.get('[data-read]').trigger('click')
    wrapper.unmount()
    wrapper = open('inn')
    expect(wrapper.find('[data-read]').exists()).toBe(false)
    expect(wrapper.findAll('.wharf-steps button:disabled')).toHaveLength(4)
    await wrapper.findAll('.cet-level-btn')[1].trigger('click')
    expect(wrapper.get('.atlas-lines').text()).toContain('reservation')
    expect(wrapper.find('[data-read]').exists()).toBe(true)
  })
})
