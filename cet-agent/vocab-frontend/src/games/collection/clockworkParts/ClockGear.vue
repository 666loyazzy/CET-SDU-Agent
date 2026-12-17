<script setup lang="ts">
import { computed } from 'vue'

const props = withDefaults(defineProps<{ teeth?: number }>(), { teeth: 16 })

// Draw alternating tooth tips and roots around a common shaft in local SVG units.
const rim = computed(() => {
  const points = []
  const step = (Math.PI * 2) / props.teeth
  for (let i = 0; i < props.teeth; i++) {
    for (const [offset, radius] of [
      [0, 44],
      [0.13, 50],
      [0.51, 50],
      [0.64, 44]
    ]) {
      const a = (i + offset) * step
      points.push(Math.cos(a) * radius + ',' + Math.sin(a) * radius)
    }
  }
  return points.join(' ')
})
</script>

<template>
  <g class="cw-gear" fill="currentColor">
    <path :d="'M' + rim + ' Z M 38,0 A38 38 0 1 0 -38,0 A38 38 0 1 0 38,0'" fill-rule="evenodd" />
    <path
      v-for="s in 6"
      :key="s"
      :transform="'rotate(' + s * 60 + ')'"
      d="M-5 -39 H5 L3 -34 L5 -10 H-5 L-3 -34Z"
    />
    <circle r="41" fill="none" stroke="#fff3b4" stroke-opacity=".5" stroke-width=".8" />
    <circle r="13" />
    <circle r="8" fill="none" stroke="#fff3b4" stroke-opacity=".7" stroke-width="2" />
    <circle r="4" fill="#203740" />
  </g>
</template>
