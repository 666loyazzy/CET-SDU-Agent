import { shallowRef } from 'vue'
import type { Router } from 'vue-router'
import { bookFromLevel, type Book } from '@/composables/vocabSession'

export interface TrailData {
  event_id?: string
  activity_id?: string
  material_id?: string | number
  step?: string
  correct?: boolean
  assisted?: boolean
  duration_ms?: number
  index?: number
  total?: number
  hits?: number
  source?: string
  mode?: string
  skill?: string
  tree?: { own:number; routes:number[]; hints:number; issues?:number; improved?:number }
}
type Action = 'start'|'checkpoint'|'step'|'hint'|'complete'|'review'|'mark'|'view'|'dismiss'
type Running = {id: string; level: Book; title: string; path: string; check: string}
const storageKey = 'cet-task-run-v1'
function isTaskPath(path: unknown): path is string {
  return typeof path === 'string' && (path === '/?practice=translation' || /^\/[a-z]+(?:[/?]|$)/.test(path))
}
function readTask(): Running | null {
  try {
    const run = JSON.parse(sessionStorage.getItem(storageKey) || 'null')
    if (run?.id && isTaskPath(run.path)) return run
  } catch { /* private browsing */ }
  return null
}
export const currentTask = shallowRef<Running | null>(readTask())
let tracking = true
export function clearTask() {
  currentTask.value = null
  try { sessionStorage.removeItem(storageKey) } catch { /* session-only UI */ }
}
const settings = (e: Event) => {
  tracking = (e as CustomEvent).detail.tracking !== false
  if (!tracking) clearTask()
}
const cleared = (e: Event) => {
  if (currentTask.value?.level === (e as CustomEvent).detail.level) clearTask()
}
window.addEventListener('cet-learning-settings', settings)
window.addEventListener('cet-learning-cleared', cleared)
if (import.meta.hot) import.meta.hot.dispose(() => {
  window.removeEventListener('cet-learning-settings', settings)
  window.removeEventListener('cet-learning-cleared', cleared)
})
function nonce() {
  return Array.from(crypto.getRandomValues(new Uint32Array(4)), n => n.toString(16)).join('-')
}
function normalize(s: string) {
  return s.toLowerCase().replace('-', '') === 'cet6' ? 'cet6' : bookFromLevel(s)
}

// The transaction on the server checks consent again, including across tabs.
// No pending offline queue or text payload survives a privacy setting change.
export function trackLearning(module: string, action: Action, level: string, data: TrailData = {}) {
  if (!tracking) return
  const { event_id, ...fields } = data
  const book = normalize(level)
  const event = {module, action, level:book, data:fields, event_id:event_id || nonce()}
  const send = () => fetch('/api/progress/events', {
    method:'POST', keepalive:true, headers:{'Content-Type':'application/json'}, body:JSON.stringify(event)
  })
  return Promise.resolve().then(send).catch(() => tracking ? send() : null).then(res => {
    if (res?.ok) window.dispatchEvent(new CustomEvent('cet-learning-change', {detail:{level:book,action}}))
  }).catch(() => { /* recording never blocks or retries the learning operation */ })
}

export async function startLearningTask(task: {id: string; path: string; title: string; check: string}, level: string, router: Router) {
  const book=normalize(level)
  const response = await fetch('/api/progress/recommendations/feedback', {
    method:'POST',headers:{'Content-Type':'application/json','X-CET-Submission':nonce()},
    body:JSON.stringify({id:task.id, level:book, action:'start'})
  })
  if (!response.ok) throw new Error('建议已更新，请刷新后重试。')
  const {path, run_id} = await response.json()
  if (!isTaskPath(path) || !router.resolve(path).matched.length) {
    throw new Error('练习入口已变化，请重新选择。')
  }
  clearTask()
  if (run_id) {
    const run = {id:run_id,level:book,title:task.title,path,check:task.check}
    currentTask.value = run
    try { sessionStorage.setItem(storageKey,JSON.stringify(run)) } catch { /* private browsing */ }
  }
  await router.push(path)
}
