import { writingRewrites, type WritingLevel } from '@/content/writingRewrites'
import { rewrittenSentence } from './writingRewrite'

export const goals = { natural: '更自然', formal: '更正式', concise: '更简洁' }
export type Goal = keyof typeof goals
type Change = { before: string; after: string; reason: string }
export type Upgrade = {
  upgraded: string
  explanation: string
  changes: Change[]
  mode: 'local' | 'model'
}

type Rule = [RegExp, string, string]

const common: Rule[] = [
  [/\bdiscuss about\b/gi, 'discuss', 'discuss 可以直接接讨论的内容。'],
  [/\bdiscussed about\b/gi, 'discussed', 'discuss 是及物动词，过去式后也不需要 about。'],
  [/\bin my personal opinion\b/gi, 'in my opinion', 'my 已经表明这是个人看法。'],
  [/\bdue to the fact that\b/gi, 'because', 'because 可以直接引出原因。'],
  [/\bin order to\b(?!\s+not\b)/gi, 'to', '用 to 加动词就能说明目的。'],
  [/\bat the present time\b/gi, 'currently', '一个副词就能交代时间。'],
  [/\bon a daily basis\b/gi, 'daily', 'daily 已经包含每天的意思。'],
  [/\bwith the exception of\b/gi, 'except for', '用常见的介词短语说明例外。'],
  [/\bin spite of the fact that\b/gi, 'although', '用 although 直接引出让步从句。'],
  [/\bfor the purpose of (?=\w+ing\b)/gi, 'for ', 'for 加动名词就能说明用途。'],
  [/\bmake a decision to\b/gi, 'decide to', '直接用动词 decide 表达决定。'],
  [/\bmade a decision to\b/gi, 'decided to', '用 decided 保留过去时，减少多余的名词结构。'],
  [/\bhas the ability to\b/gi, 'can', 'can 可以直接表达具备某种能力。'],
  [/\bplay a very important role in\b/gi, 'play a key role in', 'a key role 强调关键作用，表达更紧凑。'],
  [/\bplays a very important role in\b/gi, 'plays a key role in', 'a key role 表示关键作用，保留第三人称单数 plays。'],
  [/\ba lot of (?=(?:students|people|schools|teachers|books|families|universities|problems|opportunities|resources|countries|children|skills|advantages|benefits|ways|jobs|things)\b)/gi, 'many ', '这里修饰可数名词复数，用 many 更直接。'],
  [/\ba large number of(?=\s+(?:students|people|schools|teachers|families|users|children|countries)\b)/gi, 'many', 'many 直接修饰可数名词复数。'],
]

const natural: Rule[] = [
  [/\bmore and more(?=\s+(?:students|people|schools|families|companies|universities|countries)\b)/gi, 'a growing number of', 'a growing number of 接复数名词，突出数量持续增加。'],
  [/\bget (?=(?:new |useful |practical )?skills\b)/gi, 'acquire ', 'acquire skills 表示通过学习或实践掌握技能。'],
  [/\bget (?=(?:valuable |practical |work )?experience\b)/gi, 'gain ', 'gain experience 是积累经验的常见搭配。'],
  [/\blearn (?=(?:new |useful )?knowledge\b)/gi, 'acquire ', '英语里常用 acquire knowledge 表示获取知识。'],
  [/\bimprove (?=(?:my |our |your |their )?vocabulary\b)/gi, 'expand ', 'expand vocabulary 表示扩大词汇量。'],
  [/\bgood for(?=\s+(?:(?:our|your|their|my|public|mental|physical) )?health\b)/gi, 'beneficial to', 'beneficial to health 表示有益健康。'],
  [/\bdo a research on\b/gi, 'conduct research on', 'research 表示研究活动时通常不可数。'],
  [/\bmake a progress\b/gi, 'make progress', 'progress 是不可数名词，前面不加 a。'],
  [/\bvery important(?=\s+(?:for|to|in)\b|[.,!;:]|$)/gi, 'crucial', 'crucial 表示极其重要，把强调的意思放进形容词。'],
]

const formal: Rule[] = [
  [/\bcan['’]t\b/gi, 'cannot', '正式写作中可以把否定缩写展开。'],
  [/\bwon['’]t\b/gi, 'will not', '展开缩写，保留将来的含义。'],
  [/\bdon['’]t\b/gi, 'do not', '展开否定缩写，更适合书面表达。'],
  [/\bdoesn['’]t\b/gi, 'does not', '展开缩写，保留第三人称单数形式。'],
  [/\bI think that\b/g, 'I believe that', '用 believe 引出自己的观点，语气更正式。'],
  [/\bfind out how\b/gi, 'determine how', '用 determine 引出需要查明的问题。'],
  [/\ba lot of (?=(?:time|money|effort|attention|evidence|support)\b)/gi, 'considerable ', 'considerable 可以修饰这里的不可数名词，表示数量可观。'],
]

const normalize = (s: string) => s.trim().replace(/\s+/g, ' ').replace(/[’]/g, "'").replace(/\.$/, '').toLowerCase()
const noMatch = '本地没有找到能稳妥保留原意的改法。可以补充完整语境，或使用 AI 润色。'

export function localUpgrade(input: string, level: WritingLevel, goal: Goal): Upgrade {
  const text = input.trim()
  const empty = (explanation: string): Upgrade => ({ mode: 'local', upgraded: '', changes: [], explanation })
  if (!text || [...text].length > 600) return empty('请输入 1 至 600 个字符。')
  if (/\p{Script=Han}/u.test(text)) return empty('本地只能润色英文。中文或中英混写需要 AI 才能改写成英文。')
  const book = writingRewrites[level]
  const key = normalize(text)
  for (const item of [...book.word, ...book.phrase, ...book.structure]) {
    if (normalize(item.source) !== key) continue
    const upgraded = rewrittenSentence(item)
    if (goal === 'concise' && upgraded.length >= text.length) continue
    const before = item.target?.original ?? text
    const after = item.target ? item.answers[0] : upgraded
    return { mode: 'local', upgraded, explanation: item.explanation, changes: [{ before, after, reason: item.explanation }] }
  }

  const rules = goal === 'concise' ? common : [...(goal === 'formal' ? formal : []), ...natural, ...common]
  const changes: Change[] = []
  let upgraded = text
  for (const [pattern, next, reason] of rules) {
    upgraded = upgraded.replace(pattern, (match: string, offset: number, whole: string) => {
      const prefix = whole.slice(0, offset)
      if (/(?:\bnot|\bnever|\bno|\bhardly|\w+n['’]t)\s+$/i.test(prefix) ||
          /[\w'’/-]$/.test(prefix) || /^[A-Z ]+$/.test(match)) return match
      const result = /^[A-Z]/.test(match) ? next.charAt(0).toUpperCase() + next.slice(1) : next
      const before = match.trim()
      const after = result.trim()
      if (before === after) return match
      if (!changes.some(c => c.before === before && c.after === after)) changes.push({ before, after, reason })
      return result
    })
  }
  if (!changes.length) return empty(noMatch)
  const summary = { natural: '调整了英语搭配和重复用词。', formal: '调整了用词，使表达更适合作文。', concise: '精简了冗长表达。' }
  return { mode: 'local', upgraded, changes, explanation: summary[goal] }
}

export function parseUpgrade(value: unknown, input: string): Upgrade {
  const data = value as Partial<Upgrade> | null
  if (!data || (data.mode !== 'model' && data.mode !== 'local') || typeof data.upgraded !== 'string' ||
      typeof data.explanation !== 'string' || !data.explanation.trim() || !Array.isArray(data.changes)) {
    throw new Error('Invalid upgrade response')
  }
  const upgraded = data.upgraded.trim()
  if (!upgraded || upgraded.replace(/\s+/g, ' ') === input.trim().replace(/\s+/g, ' ')) {
    return { mode: data.mode, upgraded: '', changes: [], explanation: upgraded ? '这次没有得到不同的表达，原文已保留。' : data.explanation }
  }
  if (!/[a-z]/i.test(upgraded) || /\p{Script=Han}/u.test(upgraded)) throw new Error('Expected English')
  const changes = data.changes.filter(c => c && [c.before, c.after, c.reason].every(x => typeof x === 'string' && x.trim()) &&
    c.before !== c.after && input.includes(c.before) && upgraded.includes(c.after))
  return { mode: data.mode, upgraded, changes, explanation: data.explanation }
}
