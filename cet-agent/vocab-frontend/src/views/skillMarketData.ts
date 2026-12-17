export const categories = ['阅读', '写作', '听力', '口语', '词汇', '翻译', '综合'] as const
export type Category = typeof categories[number]
export interface Course {
  url: string
  notes: string
  category: Category
  title: string
}
export interface Drill {
  prompt: string
  audio?: string
  options: string[]
  answer: number
  hints: string[]
  why: string
}
export interface Workshop {
  fit: string
  limit: string
  example: string
  moves: string[]
  tasks: Drill[]
}
export interface Method {
  workshop?: Workshop
  title: string
  category: Category
  summary: string
  steps: string[]
  source: string
  author: string
  version: string
}
export interface Skill extends Method {
  course?: {
    teacher: string
    account: string
    video: string
    part: string
    seconds: number
    views: number
    date: string
    basis: string
    minutes: number
    quiz: {prompt:string, options:string[], answer:number, why:string}
  }
  id: string
  visibility: 'builtin' | 'private' | 'public'
  mine: boolean
  installed: boolean
  installs: number
}
export interface Job {
  id: string
  status: 'queued' | 'running' | 'done' | 'failed'
  message: string
  skill_id: string | null
}

export interface SkillMarket {
  skills: Skill[]
  jobs: Job[]
  active_id: string | null
}

export async function setTeaching(skillId: string | null) {
  return request<{ active_id: string | null }>('/active', { skill_id: skillId })
}

export async function request<T>(path = '', data?: object, remove = false): Promise<T> {
  const controller = new AbortController()
  const timer = window.setTimeout(() => controller.abort(), 25000)
  try {
    const response = await fetch('/api/skills' + path, {
      method: remove ? 'DELETE' : data ? 'POST' : 'GET',
      headers: data ? { 'Content-Type': 'application/json' } : {},
      body: data ? JSON.stringify(data) : undefined,
      signal: controller.signal,
      cache: 'no-store'
    })
    const result = await response.json().catch(() => null)
    if (!response.ok) {
      const detail = result?.detail
      throw new Error(typeof detail === 'string' ? detail : detail?.[0]?.msg || '操作失败，请稍后重试')
    }
    return result as T
  } finally {
    window.clearTimeout(timer)
  }
}

function portable({ title, category, summary, steps, source, author, version, workshop }: Method): Method {
  return { title, category, summary, steps, source, author, version, ...(workshop ? {workshop} : {}) }
}

export function parseMethod(text: string): Method {
  let item
  try {
    item = JSON.parse(text.trim())
  } catch {
    throw new Error('JSON 格式有误，请选择从方法详情导出的 JSON 文件。')
  }
  const hasText = (v: unknown) => typeof v === 'string' && Boolean(v.trim())
  if (!item || !categories.includes(item.category) || !hasText(item.title) || !hasText(item.summary)
    || !Array.isArray(item.steps) || !item.steps.length || !item.steps.every(hasText)
    || ![item.source, item.author, item.version].every(v => typeof v === 'string')) {
    throw new Error('请检查方法名称、分类、简介、步骤列表、来源、作者和版本字段。')
  }
  const w = item.workshop
  const triple = (values: unknown, check: (value: unknown)=>boolean) => Array.isArray(values) && values.length===3 && values.every(check)
  if (w && (![w.fit,w.limit,w.example].every(hasText) || !triple(w.moves,hasText)
    || !triple(w.tasks,(raw)=>{
      const t = raw as Drill
      return !!t && hasText(t.prompt) && hasText(t.why) && (!t.audio || hasText(t.audio))
        && triple(t.options,hasText) && new Set(t.options).size===3 && [0,1,2].includes(t.answer)
        && triple(t.hints,v=>typeof v==='string') && t.hints.every((h,i)=>i===t.answer ? h==='' : hasText(h))
    }))) throw new Error('请核对示范、三道练习和各选项的反馈。')
  return portable(item)
}

function line(value: string) {
  return value.replace(/\s+/g, ' ').trim().replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;')
    .replace(/([\\`*_{}[\]()#+.!|~-])/g, '\\$1')
}

function lessonMarkdown(w: Workshop) {
  return [
    '## 使用条件', '', line(w.fit), '', line(w.limit), '',
    '## 示范', '', line(w.example), '', ...w.moves.map((v,i)=>(i+1)+'. '+line(v)), '',
    '## 分步练习', '', '每次只展示当前题目，等待作答。答错时只给对应线索，让学生重试。答对后再讲依据，换题复测。', '',
    ...w.tasks.flatMap((q,i) => [
      '### '+['辨认','应用','迁移'][i], '', ...(q.audio ? ['朗读材料　'+line(q.audio),''] : []),
      line(q.prompt), '', ...q.options.map((v,j)=>'- '+ 'ABC'[j]+'. '+line(v)), '',
      ...q.hints.flatMap((h,j)=>h?['选 '+ 'ABC'[j]+' 时提示　'+line(h),'']:[]),
      '核对 '+ 'ABC'[q.answer]+'　'+line(q.why), ''
    ])
  ]
}

export function download(skill: Skill, markdown: boolean) {
  const method = portable(skill)
  const name = skill.id.toLowerCase().replace(/[^a-z0-9]+/g, '-').slice(0, 58).replace(/^-|-$/g, '')
  const content = markdown ? [
    '---', 'name: cet-' + (name || 'practice'), 'description: ' + JSON.stringify(method.summary.replace(/\s+/g, ' ')),
    '---', '', '# ' + line(method.title), '', line(method.summary), '', '## 带练步骤', '',
    ...method.steps.map((step, index) => (index + 1) + '. ' + line(step)), '',
    ...(method.workshop ? lessonMarkdown(method.workshop) : []),
    '- 分类：' + method.category, '- 作者：' + line(method.author), '- 版本：' + line(method.version),
    '- 来源：' + line(method.source),
    ...(skill.course ? ['- 课程参考：' + line(skill.course.teacher + ' · ' + skill.course.video),
      '- 课程依据：' + line(skill.course.basis)] : []),
    ...(skill.visibility === 'public' ? ['- 许可：[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)'] : [])
  ].join('\n') : JSON.stringify(method, null, 2)
  const link = document.createElement('a')
  const url = URL.createObjectURL(new Blob([content], { type: markdown ? 'text/markdown;charset=utf-8' : 'application/json' }))
  link.href = url
  link.download = markdown ? 'SKILL.md' : (name || 'cet-skill') + '.json'
  link.click()
  window.setTimeout(() => URL.revokeObjectURL(url), 1000)
}
