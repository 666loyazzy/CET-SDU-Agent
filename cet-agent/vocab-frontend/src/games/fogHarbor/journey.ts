import type { Book } from '@/composables/vocabSession'
import { reviewGap } from '@/utils/practiceReview'
import { shuffled } from '@/utils/spelling'
import { isHarborWord, type HarborWord } from './content'
import { chapterCount, type Puzzle, initialInput, matches } from './missions'

export const challenges = ['行李侦探', '神秘电台'] as const
export type Challenge = 0 | 1
export type Page = Challenge | 'final'

export interface WordNote {
  word: HarborWord
  example: string
  remaining: number | null
}
export interface Step {
  source: number
  seen: number[]
  heard: boolean
  assisted: boolean
  mistakes: number
  input: number[]
  order: number[]
  excluded: number[]
  solved: boolean
}
export interface Trail {
  alternate: boolean
  index: number
  steps: Step[]
}
export interface Journey {
  round: number
  page: Page
  trails: [Trail, Trail]
  notes: WordNote[]
}

export function newStep(): Step {
  return {
    source: 0,
    seen: [0],
    heard: false,
    assisted: false,
    mistakes: 0,
    input: [],
    order: [],
    excluded: [],
    solved: false
  }
}
export function prepare(step: Step, puzzle: Puzzle) {
  if (!step.input.length) step.input = initialInput(puzzle)
  if (
    !step.order.length &&
    (puzzle.kind === 'cases' || puzzle.kind === 'order' || puzzle.kind === 'select')
  ) {
    const length = puzzle.kind === 'cases' ? 3 : puzzle.options.length
    step.order = shuffled(Array.from({ length }, (_, i) => i))
  }
}
export function newTrail(previous?: Trail): Trail {
  return { alternate: previous ? !previous.alternate : false, index: 0, steps: [newStep()] }
}
export function startJourney(previous?: Journey): Journey {
  return {
    round: previous ? previous.round + 1 : 1,
    page: 0,
    trails: [newTrail(previous?.trails[0]), newTrail(previous?.trails[1])],
    notes: previous?.notes ?? []
  }
}
export function solvedCount(trail: Trail) {
  return trail.steps.filter((s) => s.solved).length
}
export function wins(game: Journey) {
  return game.trails.map((trail) => solvedCount(trail) === chapterCount)
}
export function dueNotes(notes: WordNote[]) {
  return notes.filter((n) => n.remaining === 0)
}
export function noteWord(notes: WordNote[], word: HarborWord, example: string) {
  const n = notes.find((n) => n.word === word)
  if (n) {
    n.example = example
    n.remaining = reviewGap
  } else notes.push({ word, example, remaining: reviewGap })
}
export function submit(game: Journey, step: Step, puzzle: Puzzle) {
  if (step.solved) return
  if (matches(puzzle, step.input)) {
    step.solved = true
    for (const n of game.notes) {
      if (n.remaining) n.remaining--
    }
  } else {
    step.mistakes++
    if (puzzle.kind === 'cases' || puzzle.kind === 'select') step.excluded.push(step.input[0])
  }
}
export function visit(trail: Trail, index: number) {
  if (index < 0 || index >= chapterCount || index > solvedCount(trail)) return
  if (!trail.steps[index]) trail.steps.push(newStep())
  trail.index = index
}

const key = (book: Book) => 'cet-fog-harbor-v2-' + book
export function saveJourney(book: Book, game: Journey) {
  try {
    localStorage.setItem(key(book), JSON.stringify(game))
    return true
  } catch {
    return false
  }
}

function validNote(n: WordNote) {
  return isHarborWord(n.word) && typeof n.example === 'string'
}
function validTrail(t: Trail) {
  return (
    typeof t.alternate === 'boolean' &&
    Array.isArray(t.steps) &&
    t.steps.length > 0 &&
    t.steps.length <= chapterCount &&
    Number.isInteger(t.index) &&
    !!t.steps[t.index] &&
    t.steps.every(
      (s, i) =>
        (s.solved || i === t.steps.length - 1) &&
        Number.isInteger(s.source) &&
        s.source >= 0 &&
        s.source < 3 &&
        [s.input, s.seen, s.order, s.excluded].every(
          (a) => Array.isArray(a) && a.every(Number.isInteger)
        ) &&
        Number.isSafeInteger(s.mistakes) &&
        s.mistakes >= 0
    )
  )
}

// Version one had a single case and a single ferry announcement. Each is now chapter one.
function fromOriginal(book: Book): Journey | null {
  const old = JSON.parse(localStorage.getItem('cet-fog-harbor-v1-' + book) || 'null')
  if (!old?.detective || !old?.radio) return null
  const game = startJourney()
  if (Number.isSafeInteger(old.round) && old.round > 0) game.round = old.round
  game.notes = (Array.isArray(old.notes) ? old.notes : [])
    .filter(validNote)
    .map((n: WordNote & { gap?: string[] | null }) => ({
      word: n.word,
      example: n.example,
      remaining: n.gap === null ? null : Math.max(0, reviewGap - (n.gap?.length ?? 0))
    }))
  const [detective, radio] = game.trails
  detective.alternate = !!old.detective.alternate
  const d = detective.steps[0]
  d.source = old.detective.source === 'slip' ? 2 : old.detective.source === 'clerk' ? 1 : 0
  if (d.source) d.seen.push(d.source)
  if (
    Array.isArray(old.detective.order) &&
    old.detective.order.slice().sort().join(',') === '0,1,2'
  )
    d.order = old.detective.order
  d.excluded = [0, 2].filter((id) => old.detective.excluded?.includes(id))
  d.mistakes = d.excluded.length
  if (old.detective.found) {
    d.solved = true
    d.input = [1]
    visit(detective, 1)
  }
  const r = radio.steps[0]
  r.heard = !!old.radio.heard
  r.assisted = !!old.radio.assisted
  r.mistakes = old.radio.tries || 0
  r.input = [old.radio.minutes || 0]
  if (old.radio.result === 'ok') {
    r.solved = true
    r.input = [book === 'cet4' ? 10 : 5]
    visit(radio, 1)
  }
  game.page = old.page === 1 || (old.page !== 0 && d.solved && !r.solved) ? 1 : 0
  return game
}

export function readJourney(book: Book): Journey | null {
  try {
    const raw = localStorage.getItem(key(book))
    if (!raw) return fromOriginal(book)
    const game: Journey = JSON.parse(raw)
    if (
      !Number.isSafeInteger(game.round) ||
      game.round < 1 ||
      ![0, 1, 'final'].includes(game.page) ||
      !Array.isArray(game.trails) ||
      game.trails.length !== 2 ||
      !game.trails.every(validTrail) ||
      !game.notes.every(validNote) ||
      (game.page === 'final' && !wins(game).every(Boolean))
    )
      return null
    return game
  } catch {
    return null
  }
}
