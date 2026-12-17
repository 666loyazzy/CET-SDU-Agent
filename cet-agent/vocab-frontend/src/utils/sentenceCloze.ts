import type { ClozeSentence } from '@/content/sentenceBank'
import type { Book } from '@/composables/vocabSession'
import { normalizeWord } from './normalizeWord'

const wordPattern = /[a-zA-Z]+(?:['’‐‑-][a-zA-Z]+)*/g
const customStorageKey = 'cet-agent-custom-cloze-v1'

export function sentenceTokens(sentence: string) {
  return Array.from(sentence.matchAll(wordPattern), match => ({
    word: match[0],
    start: match.index!,
    end: match.index! + match[0].length,
  }))
}

export function makeCustomSentence(text: string, start: number, book: Book, chinese = ''): ClozeSentence | undefined {
  const tokens = sentenceTokens(text)
  const token = tokens.slice(1, -1).find(token => token.start === start)
  if (!token) return
  return { book, before: text.slice(0, start), answer: token.word, after: text.slice(token.end), chinese: chinese.trim() }
}

export function sentenceKey(entry: Pick<ClozeSentence, 'before' | 'answer' | 'after'>) {
  return JSON.stringify([entry.before.trim(), entry.answer, entry.after.trim()].map(part =>
    part.normalize('NFKC').toLowerCase().replace(/\s+/g, ' '),
  ))
}

export function matchesKeyword(entry: ClozeSentence, input: string) {
  const word = normalizeWord(input)
  return Boolean(word) && [entry.answer, ...(entry.alternatives ?? [])].some(answer => normalizeWord(answer) === word)
}

export function readCustomSentences(legacyBook: Book): ClozeSentence[] {
  try {
    const saved: unknown = JSON.parse(localStorage.getItem(customStorageKey) ?? '[]')
    if (!Array.isArray(saved)) return []
    const entries = new Map<string, ClozeSentence>()
    let migrated = false
    for (const item of saved) {
      if (typeof item?.before !== 'string' || typeof item?.answer !== 'string' ||
          typeof item?.after !== 'string' || typeof item?.chinese !== 'string') continue
      if (item.book != null && item.book !== 'cet4' && item.book !== 'cet6') continue
      const entry = makeCustomSentence(item.before + item.answer + item.after, item.before.length, item.book ?? legacyBook, item.chinese)
      if (!entry || entry.answer !== item.answer) continue
      entries.set(entry.book + sentenceKey(entry), entry)
      if (item.book == null) migrated = true
    }
    const result = [...entries.values()]
    if (migrated) saveCustomSentences(result)
    return result
  } catch { return [] }
}

export function saveCustomSentences(entries: readonly ClozeSentence[]) {
  try { localStorage.setItem(customStorageKey, JSON.stringify(entries)) } catch { /* Still available for this session. */ }
}
