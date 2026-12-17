import type { StageProps } from '../stageKit'

// Object IDs are those of the story, never the shuffled display positions.
export const exhibits = [
  ['rabbitClock', 'starClock', 'rabbitPhoto', 'starPhoto'],
  ['boat', 'bridge', 'moon', 'cloud'],
  ['thread', 'glass', 'patch', 'drape'],
  ['moon', 'bridge', 'boat'],
  ['darkroom', 'packing', 'repair', 'class'],
  ['spring', 'summer', 'autumn', 'winter'],
  ['lid', 'ledger', 'ledger', 'lid'],
  ['bell', 'bird', 'moon', 'boat']
] as const

export const rooms = [
  '底片陈列厅',
  '光影实验室',
  '修复档案室',
  '原件展柜',
  '夜间回廊',
  '地下库房',
  '发运室',
  '月下剧场'
]
export const actions = [
  '挂上照片',
  '试灯放映',
  '调取档案',
  '撤下影板',
  '沿路线查找',
  '查验木箱',
  '盖章追查',
  '拉开帷幕'
]
export const prompts = [
  '选一张底片显影',
  '灯源 → 白幕',
  '取出两张修复卡',
  '挑出要撤下的展品',
  '依次设置推车停靠点',
  '标记两只木箱',
  '填写箱号与原因',
  '依次排入演出动作'
]
export const initials = ['春', '夏', '秋', '冬']
export function seasonId(props: StageProps, id: number) {
  return initials.indexOf(props.data.options[id]?.charAt(0))
}
export function exhibit(props: StageProps, id: number) {
  if (props.index === 2 && id === 1 && props.book === 'cet6') return 'rim'
  if (props.index === 6) return props.data.options[id]?.includes('箱盖') ? 'lid' : 'ledger'
  return exhibits[props.index]?.[id] ?? ''
}

export const seasons = ['#d16c83', '#2b9086', '#d58042', '#5c83bc']
export const shelfY = { 上: 71, 中: 121, 下: 171 } as const
export function crateY(option: string) {
  const shelf = option.match(/(上|中|下)层/)?.[1] as keyof typeof shelfY
  return shelfY[shelf] ?? 121
}
