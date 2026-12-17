import type { PassageDto } from '@/api/listening'

// Keep every original whitespace/newline; only add inline click targets.
export function splitTranscript(transcript: string) {
  const parts: { text: string; kind: 'sentence' | 'space' | 'speaker' }[] = []
  const abbreviations = /(?:\b(?:Mr|Mrs|Ms|Dr|Prof|Sr|Jr|St|vs|etc)|\b[A-Z]|\b(?:e\.g|i\.e))\.$/i
  for (const line of transcript.split(/(\r?\n)/)) {
    if (!line) continue
    if (/^\s+$/.test(line)) { parts.push({ text: line, kind: 'space' }); continue }
    const speaker = line.match(/^([ \t]*[MW][:：][ \t]*)/)
    if (speaker) parts.push({ text: speaker[0], kind: 'speaker' })
    const text = speaker ? line.slice(speaker[0].length) : line
    let start = 0
    function append(end: number) {
      const chunk = text.slice(start, end)
      const match = chunk.match(/^(\s*)([\s\S]*?)(\s*)$/)!
      if (match[1]) parts.push({ text: match[1], kind: 'space' })
      if (match[2]) parts.push({ text: match[2], kind: 'sentence' })
      if (match[3]) parts.push({ text: match[3], kind: 'space' })
      start = end
    }
    for (let i = 0; i < text.length; i++) {
      if (!/[.!?]/.test(text[i])) continue
      if (text[i] === '.' && abbreviations.test(text.slice(start, i + 1))) continue
      let end = i + 1
      while (end < text.length && /[.!?"'”’)]/.test(text[end])) end++
      if (end < text.length && !/\s/.test(text[end])) continue
      append(end)
      i = end - 1
    }
    if (start < text.length) append(text.length)
  }
  let offset = 0
  return parts.map(part => {
    const start = offset
    offset += part.text.length
    return { ...part, start, end: offset }
  })
}

export type TranscriptSentence = ReturnType<typeof splitTranscript>[number]
export const subtitleSentences = (text: string) => splitTranscript(text).filter(part => part.kind === 'sentence')
const normalize = (text: string) => text.replace(/^[MW][:：]\s*/, '').replace(/\s+/g, ' ').trim()
export function sentenceClip(passage: PassageDto, offset: number) {
  const rows = subtitleSentences(passage.transcript)
  const target = rows.findIndex(row => row.start === offset)
  if (target < 0) return undefined
  const clips = (passage.audio_segments || []).filter(clip => clip.kind === 'transcript')
  if (clips.length === rows.length && clips.every((clip, i) => normalize(clip.text) === normalize(rows[i].text))) return clips[target]
  const text = normalize(rows[target].text)
  const matches = clips.filter(clip => normalize(clip.text) === text)
  return matches.length === 1 && rows.filter(row => normalize(row.text) === text).length === 1 ? matches[0] : undefined
}
