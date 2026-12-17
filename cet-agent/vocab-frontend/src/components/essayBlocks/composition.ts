import { breaks, connectionTip, nextStep, pickPosition, plan } from './connections'
import { bank, examples, pieces, slots } from './content'

export type Draft = {
  prompt: string
  paragraphs: number[][]
  values: Record<string, string>
  variants: Record<number, number>
  plural: boolean
}

export const pieceById = (id: number) => pieces.find(p => p.id === id)!
export const suggested = pieces.map(p => p.id)
export const frames = [
  { title: '设问与回应', start: 2, end: 5 },
  { title: '背景与行动', start: 0, end: 6 },
  { title: '变化与展望', start: 1, end: 7 },
  { title: '现象与选择', start: 3, end: 8 },
  { title: '目标与路径', start: 4, end: 9 },
  { title: '两难与抉择', start: 5, end: 10 },
]
export const groupsOfBlocks = [
  { title: '首尾', ids: [1, 9] },
  { title: '观点', ids: [5] },
  { title: '思辨', ids: [2, 3, 4] },
  { title: '例证', ids: [6, 7, 8] },
]
export const family = (id: number) => groupsOfBlocks.findIndex(g => g.ids.includes(id))
export function paragraphs(ids: number[]) {
  const rows: number[][] = []
  for (const id of ids) {
    const row = rows[rows.length-1]
    if (row && (id === 5 && row[0] === 1 || family(id) !== 0 && family(row[0]) === family(id))) row.push(id)
    else rows.push([id])
  }
  return rows
}

export function createDraft(index: number, full = false, level = 'CET-6'): Draft {
  const ex = examples[index]
  return {
    prompt: level === 'CET-4' ? ex.prompt.replace('150–200','120–180') : ex.prompt,
    variants: { ...ex.variants, 9: frames.find(frame => frame.start === ex.variants[1])!.end },
    paragraphs: full ? paragraphs(ex.order) : [],
    values: full ? { ...ex.values } : {},
    plural: false
  }
}

export function restore(value: unknown, index: number, level = 'CET-6'): Draft {
  const d = value as Draft
  if (!d || !Array.isArray(d.paragraphs) || d.paragraphs.length > suggested.length ||
      !d.paragraphs.every(a => Array.isArray(a) && a.every(id => suggested.includes(id))) ||
      new Set(d.paragraphs.flat()).size !== d.paragraphs.flat().length) return createDraft(index, false, level)
  const next = createDraft(index, false, level)
  const ids = d.paragraphs.flat()
  if (ids.includes(1) && (ids[0] !== 1 || ids[ids.length-1] !== 9)) return next
  next.paragraphs = paragraphs(ids)
  if (ids.includes(1) !== ids.includes(9)) return createDraft(index, false, level)
  next.plural = d.plural === true
  // V1 used the CET-6 default for both levels. Preserve any custom wording.
  if (typeof d.prompt === 'string' && d.prompt !== examples[index].prompt) next.prompt = d.prompt
  for (const p of pieces) {
    const v = d.variants?.[p.id]
    if (Number.isInteger(v) && p.variants[v]) next.variants[p.id] = v
  }
  for (const key of Object.keys(slots)) {
    if (typeof d.values?.[key] === 'string') next.values[key] = d.values[key]
  }
  return next
}

export function join(d: Draft, id: number, variant: number, at?: number) {
  const ids = d.paragraphs.flat()
  const body = ids.filter(n=>family(n)>0)
  if (id===1) {
    const frame=frames[variant]
    if (!frame) return '请选择首尾组合'
    d.variants[1]=frame.start
    d.variants[9]=frame.end
    d.paragraphs=paragraphs([1,...body,9])
    return ''
  }
  if (!pieceById(id)?.variants[variant]) return '请选择句型'
  if (id===9) {
    if (!ids.includes(9)) return '请先放入首尾组合'
    d.variants[9]=variant
    return ''
  }
  const target=at===undefined ? pickPosition(body,id) : plan(body,id,at)
  if (target.reason) return target.reason
  d.variants[id]=variant
  d.paragraphs=paragraphs(ids.includes(1) ? [1,...target.order,9] : target.order)
  return ''
}

export function detach(d:Draft,id:number) {
  const ids=d.paragraphs.flat()
  const body=ids.filter(n=>family(n)>0)
  const rest=body.filter(n=>n!==id)
  const issues=breaks(rest)
  if (family(id) && issues.length>breaks(body).length) return issues[0].message
  d.paragraphs=paragraphs(family(id) && ids.includes(1) ? [1,...rest,9] : rest)
  return ''
}

export function missingPiece(d: Draft): [number, string] | undefined {
  const ids=d.paragraphs.flat()
  const body=ids.filter(n=>family(n)>0)
  const error=breaks(body)[0]
  if (error) return [error.after,error.message]
  const last=body[body.length-1] ?? 1
  if (nextStep[last]) return [nextStep[last],connectionTip(last,9)]
  if (!ids.includes(1)) return [1,'补上开头与结尾']
  if (body.length===1) return [6,'再选一种论述方式，支持你的论点']
}

export const clean = (text:string) => text.trim().replace(/[.。！!?？,，;；]+$/,'').trim()

export function tokens(d: Draft, id: number) {
  let s = pieceById(id).variants[d.variants[id] ?? 0].text
  if (id === 9 && !s.includes('{topic}')) s = 'That is where {topic} can make a difference. ' + s
  if (d.plural) {
    s = s.replace('What does {topic}', 'What do {topic}')
      .replace('{topic} has ', '{topic} have ')
      .replace('{topic} is not solely', '{topic} are not solely')
      .replace('{topic} deserves ', '{topic} deserve ')
      .replace('{topic} matters', '{topic} matter')
      .replace('on its potential', 'on their potential')
      .replace('that it can', 'that they can')
  }
  return s.split(/(\{[a-zA-Z]+\})/).map((token,i) => {
    if (!token.startsWith('{')) return { text: token, key: '' }
    const key = token.slice(1,-1)
    const val = clean(d.values[key] || '')
    return { key, text: i === 1 && s.startsWith('{') ? val.charAt(0).toUpperCase() + val.slice(1) : val }
  })
}

export function warnings(d: Draft) {
  const notes: string[] = []
  const active = d.paragraphs.flat()
  for (const [i,id] of active.entries()) {
    if (id===1 || id===9) continue
    const tip = connectionTip(active[i-1] ?? 1,id)
    if (tip) notes.push(tip)
  }
  if (active.includes(8) && active.includes(5) && d.variants[8] === 1 && !d.variants[5])
    notes.push('中心论点已用递进，例证分析建议改用「提炼结论」。')
  const v = d.values
  if (active.includes(5) && !d.variants[5] && v.surface && v.depth && /^about\s/i.test(v.surface) !== /^about\s/i.test(v.depth))
    notes.push('中心论点的两部分要对称，建议同时使用 about 或同时用名词短语。')
  for (const id of active) for (const token of tokens(d,id)) {
    const {key,text} = token
    if (!key || !text) continue
    const meta = slots[key]
    if (key === 'practice' && !/^(?:(?:not|[a-z]+ly)\s+)*[a-z-]+ing\b/i.test(text)) notes.push('必要行动用动名词，如 checking the facts。')
    if (meta.form.startsWith('动词原形') && /^to\s/i.test(text)) notes.push('「' + meta.label + '」从动词原形开始，去掉开头的 to。')
    if (meta.form === '完整句' && text.split(/\s+/).length < 2) notes.push('「' + meta.label + '」需要完整的主谓结构。')
    if (/[\u3400-\u9fff]/.test(text)) notes.push('「' + meta.label + '」仍有中文，试着换成英文。')
  }
  return [...new Set(notes)]
}

export function suggestions(key: string,index: number,group: string,query: string) {
  const term = query.trim().toLowerCase()
  const matches = bank.filter(b => {
    if (group ? b.group !== group : !b.slots.includes(key)) return false
    return !term || (b.en + b.zh).toLowerCase().includes(term)
  })
  const priority = (b: typeof bank[number]) => b.en === examples[index].values[key] ? 2 : Number(b.slots.includes(key))
  return matches.sort((a,b) => priority(b) - priority(a))
}
