export const shadowingRates = [0.5, 0.75, 0.85, 1, 1.25]

interface ClipProgress {
  cue: string
  review: string[]
}

export function remember<T>(key: string, value: T) {
  try {
    localStorage.setItem(key, JSON.stringify(value))
  } catch { /* The current session remains usable when storage is unavailable. */ }
}

function read(key: string): unknown {
  try {
    return JSON.parse(localStorage.getItem(key) ?? 'null')
  } catch {
    return null
  }
}

export const shadowingRateKey = 'cet-agent-shadowing-rate-v1'

export function savedShadowingRate(): number {
  const saved = read(shadowingRateKey)
  return typeof saved === 'number' && shadowingRates.includes(saved) ? saved : 1
}

export function shadowingProgressKey(level: string, clipId: string) {
  return `cet-agent-shadowing-v1:${level}:${clipId}`
}

export function savedShadowingProgress(key: string, cueIds: readonly string[]): ClipProgress {
  const saved = read(key) as Partial<ClipProgress> | null
  const review = Array.isArray(saved?.review) ? saved.review.filter(id => cueIds.includes(id)) : []
  return {
    cue: saved?.cue && cueIds.includes(saved.cue) ? saved.cue : cueIds[0],
    review: [...new Set(review)],
  }
}
