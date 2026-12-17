<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { createLoopPainter, cycleMs } from '@/visuals/rhineLoop'

const props = defineProps<{ running: boolean }>()
const canvas = ref<HTMLCanvasElement>()
let dispose: (() => void) | undefined

onMounted(() => {
  const el = canvas.value
  if (!el || typeof CanvasRenderingContext2D === 'undefined') return
  const ctx = el.getContext('2d')
  if (!ctx) return
  const root = document.documentElement
  const draw = createLoopPainter(ctx)
  // A static instance (reduced motion or conversation watermark) opens on
  // the finished emblem. Pausing an existing animation keeps its current pose.
  let clock = props.running ? 0 : .6 * cycleMs
  let frame = 0, previous = 0, visible = true
  const paint = () => draw(clock, root.dataset.theme === 'dark')
  function tick(now: number) {
    if (!previous) previous = now
    const dt = now - previous
    if (dt >= 1000 / 30 - 1) {
      clock = (clock + dt) % cycleMs
      previous = now
      paint()
    }
    frame = requestAnimationFrame(tick)
  }
  function update() {
    cancelAnimationFrame(frame)
    previous = 0
    if (props.running && visible && !document.hidden) frame = requestAnimationFrame(tick)
  }
  const resize = new ResizeObserver(() => {
    const ratio = Math.min(Math.max(window.devicePixelRatio || 1, 1.5), 2)
    el.width = Math.round(el.clientWidth * ratio)
    el.height = Math.round(el.clientHeight * ratio)
    paint()
  })
  resize.observe(el)
  const view = new IntersectionObserver(([entry]) => { visible = entry.isIntersecting; update() })
  view.observe(el)
  const mode = new MutationObserver(paint)
  mode.observe(root, { attributes: true, attributeFilter: ['data-theme'] })
  document.addEventListener('visibilitychange', update)
  const stop = watch(() => props.running, update, { immediate: true })
  dispose = () => {
    stop()
    cancelAnimationFrame(frame)
    resize.disconnect()
    view.disconnect()
    mode.disconnect()
    document.removeEventListener('visibilitychange', update)
  }
})
onBeforeUnmount(() => dispose?.())
</script>

<template>
  <div class="rl-figure" aria-hidden="true">
    <canvas ref="canvas"></canvas>
  </div>
</template>

<style scoped>
.rl-figure { position:relative; aspect-ratio:760/454; pointer-events:none; user-select:none; }
canvas { position:absolute; inset:0; width:100%; height:100%; opacity:.16; }
</style>
