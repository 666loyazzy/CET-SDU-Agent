export function normalizeWord(word: string): string {
  return word.normalize('NFKC').toLowerCase()
    .replace(/[‘’]/g, "'")
    .replace(/[‐‑]/g, '-')
    .trim()
    .replace(/^["'(\[]+|[.!?,;:"')\]]+$/g, '')
}
