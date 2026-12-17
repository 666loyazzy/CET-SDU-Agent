<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue'
const light = ref<HTMLElement | null>(null)
let frame = 0
let x = 0, y = 0, targetX = 0, targetY = 0
let media: MediaQueryList | undefined
let visible = false
function hide() {
  visible = false
  cancelAnimationFrame(frame)
  frame = 0
  if (light.value) light.value.style.opacity = '0'
}
function move(event: PointerEvent) {
  if (!media?.matches || event.pointerType !== 'mouse') return
  targetX = event.clientX
  targetY = event.clientY
  if (!visible) { x = targetX; y = targetY; visible = true }
  if (light.value) light.value.style.opacity = '1'
  if (!frame) frame = requestAnimationFrame(draw)
}
function draw() {
  frame = 0
  x += (targetX - x) * .18
  y += (targetY - y) * .18
  if (light.value) light.value.style.transform = `translate3d(${x - 220}px, ${y - 220}px, 0)`
  if (visible && Math.abs(targetX-x) + Math.abs(targetY-y) > .5) frame = requestAnimationFrame(draw)
}
function visibility() { if (document.hidden) hide() }
onMounted(() => {
  media = matchMedia('(hover:hover) and (pointer:fine) and (prefers-reduced-motion:no-preference)')
  media.addEventListener('change', hide)
  window.addEventListener('pointermove', move, {passive:true})
  window.addEventListener('blur', hide)
  document.documentElement.addEventListener('pointerleave', hide)
  document.addEventListener('visibilitychange', visibility)
})
onBeforeUnmount(() => {
  hide()
  media?.removeEventListener('change', hide)
  window.removeEventListener('pointermove', move)
  window.removeEventListener('blur', hide)
  document.documentElement.removeEventListener('pointerleave', hide)
  document.removeEventListener('visibilitychange', visibility)
})
</script>
<template><div ref="light" class="pointer-light" aria-hidden="true"></div></template>
<style scoped>
.pointer-light{position:fixed;left:0;top:0;width:440px;height:440px;border-radius:50%;z-index:6;pointer-events:none;opacity:0;contain:strict;background:radial-gradient(ellipse at 40% 40%,#ffffff55,#84baff20 34%,transparent 66%);transition:opacity .2s ease;}
@media(prefers-reduced-motion:reduce),(pointer:coarse){.pointer-light{display:none}}
</style>
