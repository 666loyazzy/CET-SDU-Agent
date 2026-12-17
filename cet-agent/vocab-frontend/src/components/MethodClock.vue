<script setup lang="ts">
import { computed, onBeforeUnmount, onDeactivated, onMounted, ref, watch } from 'vue'
import { methodProgressKey } from '@/composables/chatSessions'
import type { CetLevel } from '@/composables/vocabSession'

const props = defineProps<{ methodId: string, level: CetLevel, suggested?:number }>()
const durations = [0, 3, 5, 10, 15]
const minutes = ref(0)
const elapsed = ref(0)
const running = ref(false)
const limit = computed(() => minutes.value * 60000)
const finished = computed(() => limit.value > 0 && elapsed.value >= limit.value)
const remaining = computed(() => Math.max(0, limit.value - elapsed.value))
const state = computed(() => finished.value ? '时间到' : running.value ? '计时中' : elapsed.value ? '已暂停' : '本次练习')
const action = computed(() => running.value ? '暂停' : finished.value ? '再练一轮' : elapsed.value ? '继续' : '开始')
let storageKey = ''
let origin = 0
let timer = 0

function format(seconds: number) {
  const fields = [Math.floor(seconds / 60) % 60, seconds % 60]
  if (seconds >= 3600) fields.unshift(Math.floor(seconds / 3600))
  return fields.map(value => String(value).padStart(2, '0')).join(':')
}

function save() {
  if (!storageKey) return
  try {
    sessionStorage.setItem(storageKey, JSON.stringify({ minutes: minutes.value, elapsed: elapsed.value }))
  } catch {}
}

function measure() {
  const duration = Math.max(0, performance.now() - origin)
  elapsed.value = limit.value ? Math.min(duration, limit.value) : duration
}

function pause() {
  if (!running.value) return
  window.clearTimeout(timer)
  measure()
  running.value = false
  save()
}

function tick() {
  if (document.hidden) return pause()
  measure()
  if (finished.value) return pause()
  timer = window.setTimeout(tick, Math.ceil(1000 - elapsed.value % 1000))
}

function toggle() {
  if (running.value) return pause()
  if (document.hidden) return
  if (finished.value) elapsed.value = 0
  origin = performance.now() - elapsed.value
  running.value = true
  tick()
}

function reset() {
  pause()
  elapsed.value = 0
  save()
}

function setDuration(event: Event) {
  pause()
  minutes.value = Number((event.target as HTMLSelectElement).value)
  save()
}

function visibilityChanged() {
  if (document.hidden) pause()
}

watch([() => props.methodId, () => props.level], ([id, level]) => {
  pause()
  storageKey = ''
  minutes.value = props.suggested && durations.includes(props.suggested) ? props.suggested : 0
  elapsed.value = 0
  if (!id) return
  try {
    storageKey = methodProgressKey(sessionStorage, 'cet-method-clock:' + id, level)
    const saved = JSON.parse(sessionStorage.getItem(storageKey) || 'null')
    if (saved && durations.includes(saved.minutes) && Number.isFinite(saved.elapsed) && saved.elapsed >= 0) {
      minutes.value = saved.minutes
      elapsed.value = saved.elapsed
    }
  } catch {}
}, { immediate: true })

onMounted(() => {
  document.addEventListener('visibilitychange', visibilityChanged)
  window.addEventListener('pagehide', pause)
})
onDeactivated(pause)
onBeforeUnmount(() => {
  pause()
  document.removeEventListener('visibilitychange', visibilityChanged)
  window.removeEventListener('pagehide', pause)
})
</script>

<template>
  <div class="method-clock" role="group" aria-label="本次带练计时" :class="{ running, finished }">
    <div class="clock-reading">
      <svg width="34" height="34" viewBox="0 0 36 36" aria-hidden="true" fill="none" stroke="currentColor" stroke-linecap="round">
        <circle cx="18" cy="18" r="15" stroke-width="3" opacity=".2"/>
        <circle v-if="minutes" cx="18" cy="18" r="15" pathLength="100" stroke-width="3"
          stroke-dasharray="100" :stroke-dashoffset="100 * remaining / limit" transform="rotate(-90 18 18)"/>
        <path d="M18 9v9l6 4" stroke-width="2.2"/>
      </svg>
      <div class="clock-face">
        <div class="clock-caption">
          <span role="status">{{ state }}</span>
          <span v-if="minutes">已练 {{ format(Math.floor(elapsed / 1000)) }}</span>
        </div>
        <div class="clock-digits" role="timer" :aria-label="minutes ? '剩余时间' : '已练时长'">
          <span v-if="minutes">剩余</span>{{ format(minutes ? Math.ceil(remaining / 1000) : Math.floor(elapsed / 1000)) }}
        </div>
      </div>
    </div>
    <div class="clock-controls">
      <select :value="minutes" aria-label="练习时长" @change="setDuration">
        <option v-for="value in durations" :key="value" :value="value">{{ value ? value + ' 分钟' : '不限时' }}</option>
      </select>
      <button type="button" class="art-link" @click="toggle">{{ action }}</button>
      <button type="button" class="art-link" :disabled="!running && !elapsed" @click="reset">重置</button>
    </div>
  </div>
</template>

<style scoped>
.method-clock {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 10px 18px;
  margin-block: 12px;
  padding: 10px 13px;
  min-width: 0;
  max-width: 100%;
  box-sizing: border-box;
  border: 1px solid var(--cet-line);
  border-radius: 14px;
  background: var(--cet-surface-2);
  color: var(--cet-text);
  font-family: var(--cet-font);
  font-variant-numeric: tabular-nums;
  --clock-accent: var(--cet-brand-deep);
}
.method-clock.finished { --clock-accent: var(--flow-active); }
.clock-reading, .clock-controls, .clock-caption, .clock-digits {
  display: flex;
  align-items: center;
  min-width: 0;
}
.clock-reading { gap: 10px; }
.clock-reading svg { color: var(--clock-accent); flex: none; }
.clock-face { min-width: 0; }
.clock-caption { gap: 2px 9px; flex-wrap: wrap; font-size: 12px; line-height: 1.5; }
.clock-caption span:first-child { font-weight: 550; }
.running [role="status"], .finished [role="status"] { color: var(--clock-accent); }
.clock-digits { gap: 6px; font-size: 21px; font-weight: 650; line-height: 1.25; color: var(--cet-ink); }
.clock-digits span { font-size: 12px; color: var(--cet-text); }
.clock-controls { flex-wrap: wrap; gap: 6px; }
.clock-controls select {
  min-height: 35px;
  min-width: 0;
  max-width: 100%;
  padding: 5px 7px;
  border-radius: 9px;
  border: 1px solid var(--cet-input-border);
  color: var(--cet-input-text);
  background: var(--cet-input-bg);
  font: 500 14px/1.4 var(--cet-font);
  cursor: pointer;
}
.clock-controls select:focus-visible { outline: 2px solid var(--cet-brand); outline-offset: 2px; }
.clock-controls button { cursor: pointer; white-space: nowrap; }
.clock-controls button:disabled { opacity: .58; cursor: default; }
@media (max-width: 540px) {
  .method-clock { padding: 10px; }
  .clock-controls { flex: 1 1 100%; }
  .clock-controls > * { flex: 1 0 auto; }
  .clock-controls select { font-size: 16px; }
}
</style>
