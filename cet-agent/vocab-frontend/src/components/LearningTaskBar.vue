<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { currentTask, clearTask } from '@/utils/learningTrail'
import { currentBook } from '@/composables/vocabSession'

const route = useRoute()
const router = useRouter()
const finished = ref(false)
const follow = ref('')
const open = ref(false)
const error = ref('')
const level = ref(currentBook())
function syncLevel() { level.value = currentBook() }
window.addEventListener('cet-learning-level', syncLevel)
window.addEventListener('storage', syncLevel)
const visible = computed(() => !!currentTask.value && currentTask.value.level === level.value)
const canReturn = computed(() => currentTask.value && !finished.value &&
  route.fullPath !== currentTask.value.path && router.resolve(currentTask.value.path).matched.length > 0)
async function resume() {
  const run = currentTask.value
  if (!run) return
  await refresh()
  if (run === currentTask.value && canReturn.value) {
    open.value = false
    await router.push(run.path)
  }
}
let pending: AbortController | undefined
let timer: number | undefined
function refreshSoon() {
  if (!visible.value || finished.value || document.hidden) return
  window.clearTimeout(timer)
  timer = window.setTimeout(refresh, 400)
}
async function refresh() {
  const run = currentTask.value
  if (!run || pending || finished.value || !visible.value || document.hidden) return
  const control = new AbortController()
  pending = control
  try {
    const query = new URLSearchParams({id: run.id, level: run.level})
    const res = await fetch('/api/progress/active?' + query, {signal:control.signal})
    if (!res.ok) throw Error()
    const data = await res.json()
    if (currentTask.value !== run) return
    error.value = ''
    if (data.status === 'expired') clearTask()
    if (data.status === 'completed') {
      finished.value = true
      follow.value = data.followup?.due_on ? data.followup.due_on + ' 起可复测' : '已加入学习轨迹'
      open.value = true
    }
  } catch {
    if (!control.signal.aborted) error.value = '暂时无法核对记录'
  } finally {
    if (pending === control) pending = undefined
  }
}
async function stop() {
  const run = currentTask.value
  if (!run) return
  if (!finished.value) {
    try {
      const r = await fetch('/api/progress/recommendations/feedback', {
        method:'POST', headers:{'Content-Type':'application/json'},
        body:JSON.stringify({level:run.level,id:run.id,action:'stop'})
      })
      if (!r.ok && r.status !== 404) throw Error()
    } catch {
      error.value = '暂时无法结束，请稍后重试'
      return
    }
  }
  if (currentTask.value === run) clearTask()
}
function viewProgress() {
  if (finished.value) clearTask()
  void router.push('/progress')
}
watch(currentTask, () => {
  pending?.abort()
  pending = undefined
  finished.value = open.value = false
  error.value = follow.value = ''
})
watch([visible, currentTask, finished], ([show, run, done], _, cleanup) => {
  if (!show || !run || done) return
  refreshSoon()
  const interval = window.setInterval(refresh, 30000)
  window.addEventListener('cet-learning-change', refreshSoon)
  window.addEventListener('focus', refreshSoon)
  document.addEventListener('visibilitychange', refreshSoon)
  cleanup(() => {
    window.clearInterval(interval)
    window.clearTimeout(timer)
    window.removeEventListener('cet-learning-change', refreshSoon)
    window.removeEventListener('focus', refreshSoon)
    document.removeEventListener('visibilitychange', refreshSoon)
  })
}, {immediate:true})
watch(() => route.fullPath, refreshSoon)
onBeforeUnmount(() => {
  pending?.abort()
  window.clearTimeout(timer)
  window.removeEventListener('cet-learning-level', syncLevel)
  window.removeEventListener('storage', syncLevel)
})
</script>

<template>
  <aside v-if="visible && currentTask" aria-label="今日任务" class="learning-task" :class="{ expanded: open }">
    <button type="button" class="status" :aria-expanded="open" @click="open = !open; refreshSoon()">
      <span aria-live="polite">{{ finished ? '任务已完成' : '任务进行中' }}</span>
      <span aria-hidden="true">{{ open ? '−' : '+' }}</span>
    </button>
    <div v-if="open" class="panel">
      <b>{{ currentTask.title }}</b>
      <p>{{ follow || currentTask.check }}</p>
      <p v-if="error" role="alert">{{ error }}</p>
      <div class="controls">
        <button v-if="canReturn" type="button" @click="resume">返回练习</button>
        <button v-else-if="!finished" type="button" @click="refresh">核对进度</button>
        <button type="button" @click="stop">{{ finished ? '关闭' : '结束任务' }}</button>
        <button v-if="route.path !== '/progress'" type="button" class="primary" @click="viewProgress">查看进度</button>
      </div>
    </div>
  </aside>
</template>

<style scoped>
.learning-task {position:fixed; z-index:65; bottom:calc(12px + env(safe-area-inset-bottom)); left:14px; color:var(--rl-ink);
  background:var(--rl-panel);border:1px solid var(--rl-strong-line);font:13px/1.5 var(--rl-sans);max-width:calc(100vw - 28px)}
.learning-task.expanded {width:310px}
.learning-task button {cursor:pointer;font:inherit;color:inherit;background:transparent;border:1px solid var(--rl-line);border-radius:0;padding:6px 10px}
.learning-task button:is(:hover,:focus-visible) {outline:1px solid #E07639}
.learning-task .status {display:flex;gap:14px;width:100%;align-items:center;justify-content:space-between;font-weight:700;
  border:none;background:var(--rl-stripe) left top / 100% 2px no-repeat;padding:8px 12px 6px}
.panel {padding:6px 12px 12px}
.panel p {margin:5px 0 10px}
.controls {display:flex;gap:5px;flex-wrap:wrap}
.controls .primary {color:var(--rl-panel);background:var(--rl-ink);margin-left:auto}
@media(max-width:680px){.learning-task {bottom:calc(56px + env(safe-area-inset-bottom));left:6px}.learning-task:not(.expanded) .status{font-size:11px;padding:7px;gap:4px}}
</style>
