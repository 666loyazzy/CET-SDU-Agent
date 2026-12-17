export type CetBook = 'cet4' | 'cet6'

const source = 'https://cet.neea.cn/html1/report/2609/1-1.htm'
export const CET_EXAMS = {
  cet4: { label: 'CET-4', startsAt: '2026-12-12T09:00:00+08:00', endsAt: '2026-12-12T11:20:00+08:00', source },
  cet6: { label: 'CET-6', startsAt: '2026-12-12T15:00:00+08:00', endsAt: '2026-12-12T17:25:00+08:00', source },
} as const

export function examCountdown(book: CetBook, now: number) {
  const exam = CET_EXAMS[book]
  const start = Date.parse(exam.startsAt), end = Date.parse(exam.endsAt)
  const seconds = Math.max(0, Math.ceil((start - now) / 1000))
  return {
    state: now < start ? 'upcoming' : now < end ? 'ongoing' : 'finished',
    days: Math.floor(seconds / 86400), hours: Math.floor(seconds / 3600) % 24,
    minutes: Math.floor(seconds / 60) % 60, seconds: seconds % 60,
  }
}

// Original bilingual lines written for this study space; no attributed authors.
export const STUDY_LINES = [
  ['One more word, one wider world.', '多记住一个词，世界就多打开一点。'],
  ['Let a small effort leave a lasting trace.', '让今天的小小用心，留下长久的回声。'],
  ['A steady page can carry you far.', '一页一页读下去，也能走到很远。'],
  ['Make room for the word you missed.', '给刚才没记住的词，再留一次机会。'],
  ['Your next clear sentence starts here.', '下一句从容的表达，就从这里开始。'],
  ['Keep the rhythm. Let the words arrive.', '稳住自己的节奏，让词句慢慢清晰。'],
  ['A little practice makes tomorrow lighter.', '今天多练一点，明天就轻松一点。'],
  ['Build your confidence, one return at a time.', '每一次回来复习，都在为自己添一分底气。'],
  ['Give your curiosity another page.', '让好奇心带着你，再翻一页。'],
  ['The word you learn today travels with you.', '今天学会的词，会陪你走向新的地方。'],
  ['Begin gently. Continue bravely.', '轻轻开始，认真继续。'],
  ['Leave one sentence clearer than before.', '让一句话，比刚才更清楚。'],
] as const

export function nextStudyLine(current: number, random = Math.random()): number {
  const value = Math.max(0, Math.min(.999999999, random))
  if (current < 0 || current >= STUDY_LINES.length) return Math.floor(value * STUDY_LINES.length)
  const next = Math.floor(value * (STUDY_LINES.length - 1))
  return next >= current ? next + 1 : next
}
