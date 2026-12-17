import type { Book } from '@/composables/vocabSession'
import type { Stage, Variant } from './types'

/** Each world provides its own playable board and its changing illustrations. */
export type StageProps = {
  mode: 'scene' | 'play'
  book: Book
  stage: Stage
  data: Variant
  index: number
  total: number
  order: number[]
  selected: number[]
  passed: boolean
  errors: number
  ending: boolean
}
export type StageEvents = {
  choose: [id: number]
  submit: []
  clear: []
}
