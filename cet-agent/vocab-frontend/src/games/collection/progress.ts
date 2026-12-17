import type { Book } from '@/composables/vocabSession'
import { shuffled } from '@/utils/spelling'
import { reviewGap } from '@/utils/practiceReview'
import type { Adventure, Stage } from './types'

export interface SavedTerm {
  word: string
  meaning: string
  example: string
  due: number | null
}
export interface Turn {
  order: number[]
  selected: number[]
  shown: number
  errors: number
  heard: boolean
  helped: boolean
  passed: boolean
}
export interface Run {
  current: number
  turns: Turn[]
  total: number
  rounds: number
  completed: number
  ending: boolean
  terms: SavedTerm[]
  modified: number
}
export function newTurn(stage: Stage, book: Book): Turn {
  return {
    order: shuffled(stage[book].options.map((_, i) => i)),
    selected: [],
    shown: 1,
    errors: 0,
    heard: false,
    helped: false,
    passed: false
  }
}
export function newRun(game: Adventure, book: Book, prev?: Run): Run {
  return {
    current: 0,
    turns: [newTurn(game.stages[0], book)],
    total: game.stages.length,
    rounds: (prev?.rounds ?? 0) + 1,
    completed: prev?.completed ?? 0,
    ending: false,
    terms: prev?.terms ?? [],
    modified: 0
  }
}
export const passedCount = (run: Run) => run.turns.filter((t) => t.passed).length
export function moveTo(game: Adventure, book: Book, run: Run, index: number) {
  if (index < 0 || index >= game.stages.length || index > passedCount(run)) return
  if (!run.turns[index]) run.turns.push(newTurn(game.stages[index], book))
  run.current = index
  run.ending = false
}
export function matchesAnswer(stage: Stage, book: Book, input: number[]) {
  const answer = stage[book].answer
  return (
    input.length === answer.length &&
    new Set(input).size === input.length &&
    input.every((id, i) => (stage.kind === 'multi' ? answer.includes(id) : answer[i] === id))
  )
}
export function addTerm(run: Run, word: string, meaning: string, example: string) {
  const existing = run.terms.find((n) => n.word === word)
  const note = { word, meaning, example, due: reviewGap }
  if (existing) Object.assign(existing, note)
  else run.terms.unshift(note)
}
export function submitAnswer(game: Adventure, book: Book, run: Run) {
  const t = run.turns[run.current],
    stage = game.stages[run.current]
  if (t.passed || t.selected.length !== stage[book].answer.length) return
  if (stage.mode === 'listen' ? !t.heard && !t.helped : t.shown < stage[book].lines.length) return
  if (!matchesAnswer(stage, book, t.selected)) {
    t.errors++
    return
  }
  t.passed = true
  if (passedCount(run) === run.total) run.completed++
  for (const note of run.terms) if (note.due) note.due--
}
const key = (book: Book, id: string) => 'cet-adventures-v1-' + book + '-' + id
export function saveRun(book: Book, id: string, run: Run) {
  try {
    run.modified = Date.now()
    localStorage.setItem(key(book, id), JSON.stringify(run))
    return true
  } catch {
    return false
  }
}
export function loadRun(book: Book, game: Adventure): Run | null {
  try {
    const raw = localStorage.getItem(key(book, game.id))
    if (!raw) return null
    const run: Run = JSON.parse(raw)
    if (
      !Number.isInteger(run.current) ||
      run.current < 0 ||
      run.total !== game.stages.length ||
      !Array.isArray(run.turns) ||
      !run.turns[run.current] ||
      run.turns.length > run.total ||
      !Array.isArray(run.terms) ||
      !run.terms.every(
        (n) =>
          typeof n.word === 'string' &&
          typeof n.example === 'string' &&
          typeof n.meaning === 'string'
      ) ||
      !run.turns.every((t, i) => {
        const data = game.stages[i][book]
        return (
          (t.passed || i === run.turns.length - 1) &&
          Number.isInteger(t.shown) &&
          t.shown > 0 &&
          t.shown <= data.lines.length &&
          [t.order, t.selected].every(
            (a) =>
              Array.isArray(a) &&
              new Set(a).size === a.length &&
              a.every((id) => Number.isInteger(id) && id >= 0 && id < data.options.length)
          ) &&
          t.order.length === data.options.length &&
          t.selected.length <= data.answer.length &&
          (!t.passed || matchesAnswer(game.stages[i], book, t.selected))
        )
      }) ||
      (run.ending && passedCount(run) !== run.total)
    )
      return null
    return run
  } catch {
    return null
  }
}
export function libraryProgress(book: Book, library: Adventure[]) {
  const games = library.map((game) => ({ game, run: loadRun(book, game) }))
  const played = games.filter((g) => g.run).sort((a, b) => b.run!.modified - a.run!.modified)
  return {
    games,
    recent: played.find((g) => !g.run!.ending) ?? played[0],
    finished: played.filter((g) => g.run!.completed > 0).length,
    passed: played.reduce((sum, g) => sum + passedCount(g.run!), 0)
  }
}
