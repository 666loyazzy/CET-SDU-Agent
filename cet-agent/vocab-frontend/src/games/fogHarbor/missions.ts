import type { Scene } from './art'

export type Puzzle =
  | { kind: 'cases'; blue: boolean }
  | { kind: 'select'; options: string[]; answer: number }
  | { kind: 'order'; options: string[]; answer: number[] }
  | { kind: 'code'; answer: number[] }
  | { kind: 'clock' | 'channel'; answer: number }
  | { kind: 'pass'; ribbons: string[]; desks: string[]; answer: number[] }

export type Evidence = { name: string; text: string; scene: Scene; person?: 'mia' | 'noah' }
type Mission = {
  title: string
  question: string
  puzzle: Puzzle
  hint: string
  outcome: string
}
export type Investigation = Mission & { clues: Evidence[] }
export type Transmission = Mission & {
  scene: Scene
  recording: string
  lines: string[]
}
export const chapterCount = 6
export type Chapters<T> = [T, T, T, T, T, T]

export function answerOf(puzzle: Puzzle): number[] {
  if (puzzle.kind === 'cases') return [1]
  return Array.isArray(puzzle.answer) ? puzzle.answer : [puzzle.answer]
}
export function initialInput(puzzle: Puzzle): number[] {
  switch (puzzle.kind) {
    case 'clock':
      return [0]
    case 'channel':
      return [1]
    case 'code':
      return [0, 0, 0]
    case 'pass':
      return [-1, -1]
    default:
      return []
  }
}
export function matches(puzzle: Puzzle, input: number[]) {
  const expected = answerOf(puzzle)
  return input.length === expected.length && expected.every((n, i) => n === input[i])
}
