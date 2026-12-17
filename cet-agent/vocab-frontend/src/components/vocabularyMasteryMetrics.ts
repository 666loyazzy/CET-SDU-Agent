import { STUDY_STATIONS } from './learningModelResources'

export interface VocabularyMasteryStats {
  book: string
  book_progress?: { mastered: number; total: number }
  total: number
  mastered: number
  coverage?: number
  matched_catalog?: number
  mapped_entries?: number
  source: { title: string; url: string; edition?: string | number }
  counted_by: string
}

export function masteryRatio(stats: VocabularyMasteryStats | null): number | null {
  if (!stats || !Number.isSafeInteger(stats.total) || !Number.isSafeInteger(stats.mastered)
    || stats.total <= 0 || stats.mastered < 0 || stats.mastered > stats.total) return null
  return stats.mastered / stats.total
}

export function masteryBooks(stats: VocabularyMasteryStats | null) {
  const ratio = masteryRatio(stats)
  const total = ratio == null ? 0 : stats!.total
  const each = Math.floor(total / 6), extra = total % 6
  return STUDY_STATIONS.map((id, index) => {
    const start = index * each + Math.min(index, extra)
    const size = each + (index < extra ? 1 : 0)
    const target = start + size
    const level = size ? Math.min(1, Math.max(0, (stats!.mastered - start) / size)) : 0
    return { id, number: index + 1, target, level, available: size > 0, remaining: ratio == null ? null : Math.max(0, target - stats!.mastered) }
  })
}
