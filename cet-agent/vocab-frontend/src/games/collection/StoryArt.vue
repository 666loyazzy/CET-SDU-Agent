<script setup lang="ts">
import { ref, watch, onMounted, onBeforeUnmount } from 'vue'
import { paintWorld } from './art'
import { drawHarbor } from '../fogHarbor/art'
const props = withDefaults(
  defineProps<{ id: string; step?: number; total?: number; won?: boolean }>(),
  { step: 0, total: 1, won: false }
)
const canvas = ref<HTMLCanvasElement>()
let resize: ResizeObserver | undefined
function draw() {
  if (!canvas.value) return
  if (props.id === 'harbor') drawHarbor(canvas.value, 'dock')
  else paintWorld(canvas.value, props.id, props.step / props.total, props.step, props.won)
}
watch(() => [props.id, props.step, props.won], draw, { flush: 'post' })
onMounted(() => {
  draw()
  if (typeof ResizeObserver !== 'undefined') {
    resize = new ResizeObserver(draw)
    resize.observe(canvas.value!)
  }
})
onBeforeUnmount(() => resize?.disconnect())
</script>
<template><canvas class="atlas-art" ref="canvas" aria-hidden="true" /></template>
