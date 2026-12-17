export const reviewGap = 3

interface ReviewRequest {
  key: string
  order: number
  intervening: string[]
}

interface PracticeCard {
  key: string
  review?: true
}

interface ScopeProgress {
  nextNew: number
  history: PracticeCard[]
  index: number
}

interface ReviewState {
  sequence: number
  pending: ReviewRequest[]
  scopes: Partial<Record<string, ScopeProgress>>
}

const historyLimit = 120
const positiveNumber = (value: number) => Number.isSafeInteger(value) && value > 0
const nonnegativeNumber = (value: number) => Number.isSafeInteger(value) && value >= 0

type PracticeStorage = Pick<Storage, 'getItem' | 'setItem'>

export function createPracticeReview<Entry, Category extends string = never>(entries: readonly Entry[], options: {
  keyOf: (entry: Entry) => string
  categories?: readonly Category[]
  categoryOf?: (entry: Entry) => Category
  storageKey: string
  legacyStorageKey?: string
  storage?: PracticeStorage
}) {
  const { keyOf, categoryOf, storageKey, legacyStorageKey, storage } = options
  type Scope = 'all' | Category
  const scopes: Scope[] = ['all', ...(options.categories ?? [])]
  const inScope = (entry: Entry, scope: Scope) => scope === 'all' || categoryOf?.(entry) === scope
  const byKey = new Map(entries.map(entry => [keyOf(entry), entry]))
  const pools = new Map(scopes.map(scope => [scope, entries.filter(entry => inScope(entry, scope))]))
  const state: ReviewState = { sequence: 0, pending: [], scopes: {} }

  function restore() {
    try {
      const current = storage?.getItem(storageKey)
      const raw = current ?? (legacyStorageKey && storage?.getItem(legacyStorageKey))
      if (!raw) return
      const saved = JSON.parse(raw) as ReviewState
      if (!saved || !nonnegativeNumber(saved.sequence)) return
      const validRequest = (request: ReviewRequest) => Boolean(
        request && byKey.has(request.key) && positiveNumber(request.order) && Array.isArray(request.intervening),
      )
      const pending = new Map<string, ReviewRequest>()
      for (const request of Array.isArray(saved.pending) ? saved.pending : []) {
        if (!validRequest(request)) continue
        const intervening = [...new Set(request.intervening.filter(key => key !== request.key && byKey.has(key)))].slice(0, reviewGap)
        pending.set(request.key, { ...request, intervening })
      }
      const savedScopes: ReviewState['scopes'] = {}
      for (const scope of scopes) {
        const progress = saved.scopes?.[scope]
        if (!progress || !nonnegativeNumber(progress.nextNew) || !nonnegativeNumber(progress.index) || !Array.isArray(progress.history)) continue
        const pool = pools.get(scope)!
        const validCard = (card: PracticeCard) => card && byKey.has(card.key)
        const retained = progress.history.filter(validCard)
        const history = retained.slice(-historyLimit)
        if (!history.length) continue
        const throughCurrent = progress.history.slice(0, progress.index + 1).filter(validCard).length
        let nextNew = progress.nextNew
        if (current == null) {
          // The old cursor counted both levels. Resume after this pool's last new card.
          const lastNew = retained.slice().reverse().find(card => !card.review)
          nextNew = lastNew ? pool.findIndex(entry => keyOf(entry) === lastNew.key) + 1 : 0
        }
        savedScopes[scope] = { nextNew, history, index: Math.max(0, throughCurrent - 1 - (retained.length - history.length)) }
      }
      state.sequence = Math.max(saved.sequence, ...[...pending.values()].map(request => request.order))
      state.pending = [...pending.values()]
      state.scopes = savedScopes
      if (current == null) save()
    } catch { /* Start a fresh practice session when local history is unavailable. */ }
  }

  function save() {
    try { storage?.setItem(storageKey, JSON.stringify(state)) } catch { /* Keep this session usable. */ }
  }

  function countIntervening(key: string) {
    for (const request of state.pending) {
      if (request.key !== key && request.intervening.length < reviewGap && !request.intervening.includes(key)) {
        request.intervening.push(key)
      }
    }
  }

  function getScope(scope: Scope) {
    const pool = pools.get(scope) ?? []
    const progress = state.scopes[scope] ??= { nextNew: 0, history: [], index: 0 }
    return { pool, progress }
  }

  function describe(pool: readonly Entry[], progress: ScopeProgress) {
    const card = progress.history[progress.index]
    const entry = card ? byKey.get(card.key) : undefined
    return {
      entry,
      attempt: card,
      reviewing: Boolean(card?.review),
      canGoBack: progress.index > 0,
      position: entry ? pool.indexOf(entry) + 1 : 0,
      total: pool.length,
    }
  }

  function current(scope: Scope) {
    const { pool, progress } = getScope(scope)
    const view = describe(pool, progress)
    const key = view.attempt?.key
    if (key && !state.pending.some(request => request.key === key)) return view
    const next = move(scope, 1)
    return next.attempt === view.attempt ? { ...next, entry: undefined } : next
  }

  function viewAnswer(scope: Scope) {
    const { progress } = getScope(scope)
    const key = progress.history[progress.index]?.key
    if (!key) return
    const existing = state.pending.find(request => request.key === key)
    if (existing) existing.intervening = []
    else state.pending.push({ key, order: ++state.sequence, intervening: [] })
    save()
  }

  function appendCard(progress: ScopeProgress, card: PracticeCard) {
    progress.history.push(card)
    countIntervening(card.key)
    if (progress.history.length > historyLimit) progress.history.shift()
    progress.index = progress.history.length - 1
  }

  function addEntry(entry: Entry) {
    const key = keyOf(entry)
    if (byKey.has(key)) return
    byKey.set(key, entry)
    for (const [scope, pool] of pools) {
      if (inScope(entry, scope)) pool.push(entry)
    }
    const { pool, progress } = getScope('all')
    appendCard(progress, { key })
    save()
    return describe(pool, progress)
  }

  function move(scope: Scope, direction: -1 | 1) {
    const { pool, progress } = getScope(scope)
    const leaving = progress.history[progress.index]
    if (!pool.length) return describe(pool, progress)
    const pending = new Set(state.pending.map(request => request.key))
    const forward = progress.history.findIndex((card, index) => index > progress.index && !pending.has(card.key))

    if (direction < 0) {
      progress.index = Math.max(0, progress.index - 1)
    } else if (forward >= 0) {
      progress.index = forward
    } else {
      const due = state.pending.filter(request => (
        request.intervening.length === reviewGap && request.key !== leaving?.key &&
        (scope === 'all' || pool.some(entry => keyOf(entry) === request.key))
      )).sort((a, b) => a.order - b.order)[0]

      if (due) {
        appendCard(progress, { key: due.key, review: true })
        state.pending = state.pending.filter(request => request.key !== due.key)
      } else {
        const offset = progress.nextNew % pool.length
        const ordered = pool.slice(offset).concat(pool.slice(0, offset))
        const recent = new Set(progress.history.slice(-reviewGap).map(card => card.key))
        // At the end of the pool, keep offering other prompts while reviews wait.
        const next = ordered.find(entry => !recent.has(keyOf(entry)) && !pending.has(keyOf(entry)))
          ?? ordered.find(entry => !pending.has(keyOf(entry)) && keyOf(entry) !== leaving?.key)
        if (!next) return describe(pool, progress)
        appendCard(progress, { key: keyOf(next) })
        progress.nextNew = pool.indexOf(next) + 1
      }
    }

    save()
    return describe(pool, progress)
  }

  restore()
  return { current, move, viewAnswer, addEntry }
}
