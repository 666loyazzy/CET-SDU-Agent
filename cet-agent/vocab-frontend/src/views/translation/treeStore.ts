import type { Book } from '@/composables/vocabSession'

export const compact = (value: string) => value.normalize('NFKC').replace(/\s/g, '')
export const treePrefix = (book: Book) => 'cet:tree:v1:' + book + ':'
export function treeKey(book: Book, source: string) {
  // Stable local identifier across full-width punctuation variants.
  let x = 2166136261,
    y = 5381
  for (const ch of compact(source)) {
    const n = ch.codePointAt(0)!
    x = Math.imul(x ^ n, 16777619)
    y = Math.imul(y, 33) ^ n
  }
  return treePrefix(book) + (x >>> 0).toString(36) + '-' + (y >>> 0).toString(36)
}
export function usedTree(book: Book, source: string) {
  try {
    return !!localStorage.getItem(treeKey(book, source) + ':seen')
  } catch {
    return false
  }
}
export function clearTrees(book: Book, source?: string) {
  const prefix = source ? treeKey(book, source) + ':' : treePrefix(book)
  try {
    for (const key of Object.keys(localStorage))
      if (key.startsWith(prefix)) localStorage.removeItem(key)
  } catch {
    /* private browsing */
  }
}
