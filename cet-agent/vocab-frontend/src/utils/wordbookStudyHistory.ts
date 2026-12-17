type Book = 'cet4' | 'cet6'

const WINDOW_MS = 30 * 24 * 60 * 60 * 1000

function storageKey(book: Book) {
  return `cet-agent-wordbook-study-history-${book}`
}

export function recentWordbookStudy(book: Book, now = Date.now()): Record<number, number> {
  const recent: Record<number, number> = {}
  try {
    const raw = JSON.parse(localStorage.getItem(storageKey(book)) || '{}')
    if (!raw || typeof raw !== 'object' || Array.isArray(raw)) return recent
    for (const [id, at] of Object.entries(raw)) {
      if (/^[1-9]\d*$/.test(id) && typeof at === 'number' && at >= now - WINDOW_MS && at <= now) {
        recent[Number(id)] = at
      }
    }
  } catch {
    // No usable history in this browser.
  }
  return recent
}

export function recordWordbookStudy(book: Book, wordId: number, now = Date.now()) {
  try {
    const recent = recentWordbookStudy(book, now)
    recent[wordId] = now
    localStorage.setItem(storageKey(book), JSON.stringify(recent))
  } catch {
    // Progress tracking must not block normal wordbook study.
  }
}
