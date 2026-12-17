// Shared vocab session state. 打字 (HomeView) and 默写 (DictationView) both
// read/write the same current-list-per-book here, so switching tabs picks up
// where the other one left off. Plain localStorage getters/setters (no ref
// sharing) since the two views are on different routes and never live in the
// same component tree simultaneously.

export type CetLevel = 'CET-4' | 'CET-6'
export type Book = 'cet4' | 'cet6'

const LIST_KEY_PREFIX = 'cet-agent-vocab-list-'

export function bookFromLevel(level: string | null): Book {
  return level === 'CET-6' ? 'cet6' : 'cet4'
}

export function currentLevel(): CetLevel {
  return localStorage.getItem('cet-agent-level') === 'CET-6' ? 'CET-6' : 'CET-4'
}

export function currentBook(): Book {
  return bookFromLevel(currentLevel())
}

export function getListNo(book: Book): number {
  const raw = localStorage.getItem(LIST_KEY_PREFIX + book)
  const n = Number(raw)
  return Number.isSafeInteger(n) && n > 0 ? n : 1
}

export function setListNo(book: Book, n: number): void {
  if (!Number.isSafeInteger(n) || n <= 0) return
  localStorage.setItem(LIST_KEY_PREFIX + book, String(n))
}
