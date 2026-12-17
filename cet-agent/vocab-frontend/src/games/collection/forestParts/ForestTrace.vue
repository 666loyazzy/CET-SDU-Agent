<script setup lang="ts">
defineProps<{ id: number }>()
// Same clip ids as the recorder bank. A solid line denotes pitch,
// and its luminous trail denotes intensity without revealing the order.
const traces = [
  'M7 37 Q18 37 33 31 T65 13 Q78 5 90 6',
  'M7 35 Q25 32 45 36 T91 34',
  'M21 35 L25 11 L29 32 M64 36 L68 10 L72 32',
  'M10 30 Q27 27 48 28 T89 26'
]
</script>

<template>
  <svg class="forest-trace" viewBox="0 0 98 46" preserveAspectRatio="none" aria-hidden="true">
    <path
      d="M0 12 H98 M0 23 H98 M0 34 H98 M24 0 V46 M49 0 V46 M74 0 V46"
      stroke="#84d6b8"
      stroke-opacity=".22"
      stroke-width=".7"
      fill="none"
    />
    <g :opacity="id === 3 ? 0.58 : 1" fill="none" stroke-linecap="round">
      <path :d="traces[id]" stroke="#8cffe5" stroke-width="10" opacity=".12" />
      <path :d="traces[id]" stroke="#aaf7ce" stroke-width="5" opacity=".55" />
      <path :d="traces[id]" stroke="#fff5a7" :stroke-width="id === 3 ? 1.1 : 2.4" />
    </g>
  </svg>
</template>

<style scoped>
.forest-trace {
  display: block;
  width: 100%;
  height: 100%;
  min-width: 0;
  border-radius: 5px;
  background: #123f44;
}
</style>
