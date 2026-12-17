<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { outline, type Notch } from './notch'

const props = defineProps<{ frame?: boolean; top:Notch; bottom:Notch }>()
const surface = ref<SVGSVGElement>()
const path = ref('')
let observer: ResizeObserver | undefined

onMounted(() => {
  const svg = surface.value!
  const parent = svg.parentElement!
  const gap = props.frame && parent.querySelector(':scope > .c-gap')
  const head = props.frame && parent.querySelector(':scope > .cap')
  const tail = props.frame && parent.querySelector(':scope > .tail')
  const measure = () => {
    const style = getComputedStyle(svg)
    const w = parseFloat(style.width)
    const h = parseFloat(style.height)
    if (!w || !h) return
    if (!props.frame) {
      path.value = outline(w,h,undefined,props.top,props.bottom)
      return
    }
    const box = svg.getBoundingClientRect()
    if (!box.height) return
    const opening = gap ? gap.getBoundingClientRect().top : head && head.getBoundingClientRect().bottom
    const closing = gap ? gap.getBoundingClientRect().bottom : tail && tail.getBoundingClientRect().top
    if (typeof opening !== 'number' || typeof closing !== 'number') return
    path.value = outline(w,h,{
      spine: parseFloat(style.getPropertyValue('--spine')),
      endGap: parseFloat(style.getPropertyValue('--end-gap')) || 0,
      opening: (opening-box.top)*h/box.height,
      closing: (closing-box.top)*h/box.height,
    },props.top,props.bottom)
  }
  watch(()=>[props.top,props.bottom],measure,{flush:'post'})
  measure()
  if (typeof ResizeObserver === 'undefined') return
  observer = new ResizeObserver(measure)
  observer.observe(svg)
  for (const target of [head,tail,gap]) if (target) observer.observe(target)
})
onBeforeUnmount(() => observer?.disconnect())
</script>

<template>
  <svg ref="surface" class="block-outline" :data-in="top" :data-out="bottom" aria-hidden="true" focusable="false">
    <path :d="path"/>
  </svg>
</template>

<style scoped>
svg.block-outline {
  position:absolute; inset:0; width:100%; height:100%; overflow:visible;
  z-index:-1; pointer-events:none;
}
.block-outline path {
  fill:var(--block-fill,var(--tone)); stroke:var(--block-edge,var(--edge));
  stroke-width:1.25; stroke-linejoin:round;
}
</style>
