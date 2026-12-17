export function shuffled<T>(items: readonly T[]): T[] {
  const out = items.slice()
  for (let i = out.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1))
    ;[out[i], out[j]] = [out[j], out[i]]
  }
  return out
}

export function randomBlanks(letters: string[]) {
  const positions = letters.flatMap((letter, index) => (/^[a-z]$/i.test(letter) ? [index] : []))
  const count = Math.max(1, Math.floor(positions.length / 5))
  return shuffled(positions)
    .slice(0, count)
    .sort((a, b) => a - b)
}
