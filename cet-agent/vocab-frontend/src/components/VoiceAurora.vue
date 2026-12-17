<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { motionAllowed } from '@/composables/studyMotion'
import { createWater } from '../utils/voiceWater.js'
import { waterRenderer } from '../utils/waterRenderer.js'

const props = defineProps({
  signal: { type: Object, default: null },
  active: Boolean,
  paused: Boolean,
  pitch: Number,
  level: Number
})
const canvas = ref()
const hz = computed(() => props.active && props.pitch > 0 ? Math.round(props.pitch) : '—')
const volume = computed(() => props.active && Number.isFinite(props.level) ? Math.round(props.level * 100) : '—')
let observer, surface, water, motion, frame = 0, last = 0

function resize() {
  const el = canvas.value
  if (!el) return
  const d = Math.min(window.devicePixelRatio || 1, 1.75, 1200 / Math.max(1, el.clientWidth))
  el.width = Math.max(1, Math.round(el.clientWidth * d))
  el.height = Math.max(1, Math.round(el.clientHeight * d))
  surface.draw()
}

function paint(now) {
  frame = 0
  if (document.hidden) return
  const dt = last ? (now - last) / 1000 : 1 / 60
  if (dt >= .013) {
    last = now
    const input = props.active ? props.signal?.read() : null
    const live = input && props.signal.status === 'live'
    if (water.advance(live ? input : null, dt)) surface.draw()
  }
  if (props.active || water.moving) frame = requestAnimationFrame(paint)
}

function run() {
  cancelAnimationFrame(frame)
  last = 0
  if (!surface) return
  if (props.paused || !motionAllowed.value || motion?.matches || document.hidden) {
    if (water.moving) {
      water.reset()
      surface.draw()
    }
  } else if (props.active || water.moving) {
    frame = requestAnimationFrame(paint)
  }
}

onMounted(() => {
  motion = window.matchMedia?.('(prefers-reduced-motion: reduce)')
  water = createWater()
  surface = waterRenderer(canvas.value, water)
  resize()
  if (typeof ResizeObserver !== 'undefined') {
    observer = new ResizeObserver(resize)
    observer.observe(canvas.value)
  }
  motion?.addEventListener?.('change', run)
  document.addEventListener('visibilitychange', run)
  run()
})
watch(() => [props.signal, props.active, props.paused, motionAllowed.value], run)
onBeforeUnmount(() => {
  cancelAnimationFrame(frame)
  observer?.disconnect()
  surface?.dispose()
  motion?.removeEventListener?.('change', run)
  document.removeEventListener('visibilitychange', run)
})
</script>
<template>
  <div class="voice-aurora">
    <canvas ref="canvas" aria-hidden="true"></canvas>
    <div class="aurora-readings" role="group" aria-label="实时声音读数" aria-live="off">
      <span>
        <svg viewBox="0 0 20 20" aria-hidden="true">
          <path d="M1 10c4 0 3-6 6-6s3 12 6 12 2-6 6-6" />
        </svg>
        <span class="aurora-label">音高</span>
        <b>{{ hz }}</b> Hz
      </span>
      <span>
        <svg viewBox="0 0 20 20" aria-hidden="true">
          <path d="M3 14v-3m4.5 3V8M12 14V6m4.5 8V3" />
        </svg>
        <span class="aurora-label">音量</span>
        <b>{{ volume }}</b> %
      </span>
    </div>
  </div>
</template>

<style scoped>
.voice-aurora {
  position: relative;
  width: 100%;
  min-width: 0;
  aspect-ratio: 2.35 / 1;
  min-height: 140px;
  max-height: 360px;
  overflow: hidden;
  isolation: isolate;
  border-radius: 20px;
  background: #031128;
  pointer-events: none;
}

.voice-aurora::before {
  content: '';
  position: absolute;
  inset: 0;
  background: url('../assets/voice-stage.png') center / cover no-repeat;
  opacity: .42;
}

.voice-aurora canvas {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  display: block;
}

.aurora-readings {
  position: absolute;
  inset: auto 0 0;
  padding: 10px clamp(12px, 5%, 26px);
  display: flex;
  justify-content: space-between;
  color: #d6e9ff;
  font: 12px/1.45 system-ui, sans-serif;
  font-variant-numeric: tabular-nums;
  text-shadow: 0 1px 4px #010621, 0 0 9px #010621;
  white-space: nowrap;
}

.aurora-readings > span {
  display: flex;
  align-items: center;
  gap: 4px;
}

.aurora-readings b {
  color: #f0f7ff;
  font-weight: 600;
  font-size: 14px;
  min-width: 3ch;
  text-align: right;
}

.aurora-readings svg {
  width: 16px;
  height: 16px;
  fill: none;
  stroke: #89dfff;
  stroke-width: 1.7;
  stroke-linecap: round;
}

.aurora-readings > span + span svg {
  stroke: #c0adff;
}

.aurora-label {
  position: absolute;
  width: 1px;
  height: 1px;
  overflow: hidden;
  clip-path: inset(50%);
}
</style>
