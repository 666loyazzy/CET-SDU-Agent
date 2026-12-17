<script setup lang="ts">
import { onMounted, onBeforeUnmount, ref, watch } from 'vue'
import { Brush } from './paint'
import { preview, retouch, scene } from './boards'
import type { Frame } from './photos'

const props = defineProps<{ frame: Frame; thumbnail?: number; proof?: boolean }>()
const surface = ref<HTMLCanvasElement>()
let brush: Brush | undefined
let animation = 0
let motion: MediaQueryList | undefined
let resize: ResizeObserver | undefined
let visibility: IntersectionObserver | undefined
let visible = true
let lastTick = 0
let time = 0
let focus: [number, number] = [0.5, 0.47]

function render() {
  if (!brush || !surface.value) return
  const { width, height } = surface.value
  if (!width || !height) return
  const w = (240 * width) / height
  const ctx = brush.c
  ctx.setTransform(height / 240, 0, 0, height / 240, 0, 0)
  ctx.clearRect(0, 0, w, 240)
  ctx.lineCap = 'round'
  ctx.lineJoin = 'round'
  if (props.thumbnail !== undefined) preview(brush, w, props.frame, props.thumbnail)
  else if (props.proof) retouch(brush, w, props.frame)
  else scene(brush, w, props.frame, time, focus)
}
function measure() {
  const canvas = surface.value
  if (!canvas) return
  const scale = Math.min(window.devicePixelRatio || 1, 2)
  canvas.width = Math.round(canvas.clientWidth * scale)
  canvas.height = Math.round(canvas.clientHeight * scale)
  render()
}
function tick(now: number) {
  if (now - lastTick >= 1000 / 22) {
    time += Math.min((now - lastTick) / 1000, 0.08)
    lastTick = now
    render()
  }
  animation = requestAnimationFrame(tick)
}
function schedule() {
  cancelAnimationFrame(animation)
  if (!motion?.matches && visible && !document.hidden) {
    lastTick = performance.now()
    animation = requestAnimationFrame(tick)
  }
}
function focusAt(e: PointerEvent) {
  if (!surface.value || props.frame.passed) return
  const { left, top, width, height } = surface.value.getBoundingClientRect()
  focus = [
    Math.max(0.14, Math.min(0.86, (e.clientX - left) / width)),
    Math.max(0.24, Math.min(0.76, (e.clientY - top) / height))
  ]
  render()
}

watch(() => props.frame, render)
onMounted(() => {
  if (typeof Path2D === 'undefined' || !surface.value) return
  const ctx = surface.value.getContext('2d')
  if (!ctx) return
  brush = new Brush(ctx)
  measure()
  resize = new ResizeObserver(measure)
  resize.observe(surface.value)
  if (props.thumbnail !== undefined || props.proof) return
  if ([0, 2, 3, 4].includes(props.frame.index))
    surface.value.addEventListener('pointerdown', focusAt)
  motion = window.matchMedia('(prefers-reduced-motion: reduce)')
  motion.addEventListener('change', schedule)
  document.addEventListener('visibilitychange', schedule)
  visibility = new IntersectionObserver((entries) => {
    visible = entries[0].isIntersecting
    schedule()
  })
  visibility.observe(surface.value)
  schedule()
})
onBeforeUnmount(() => {
  if (!brush) return
  cancelAnimationFrame(animation)
  resize?.disconnect()
  visibility?.disconnect()
  motion?.removeEventListener('change', schedule)
  document.removeEventListener('visibilitychange', schedule)
  surface.value?.removeEventListener('pointerdown', focusAt)
})
</script>

<template>
  <canvas ref="surface" class="reef-paint" aria-hidden="true"></canvas>
</template>

<style scoped>
.reef-paint {
  display: block;
  width: 100%;
  height: 100%;
}
</style>
