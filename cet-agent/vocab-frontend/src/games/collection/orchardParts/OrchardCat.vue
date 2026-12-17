<script setup lang="ts">
import { computed } from 'vue'
const props = defineProps<{
  coat?: 'ginger' | 'gray' | 'cream'
  scarf?: string
  happy?: boolean
  hat?: 'straw' | 'chef' | 'cap'
}>()
const fur = computed(
  () =>
    ({
      ginger: ['#ee8937', '#a74b2b'],
      gray: ['#677586', '#323449'],
      cream: ['#fff3cf', '#dca861']
    })[props.coat || 'ginger']
)
</script>

<template>
  <svg
    viewBox="0 0 100 110"
    aria-hidden="true"
    fill="none"
    stroke-linecap="round"
    stroke-linejoin="round"
  >
    <path
      d="M16 110q2-35 33-37t35 37Z"
      :fill="scarf || '#31695e'"
      stroke="#592f36"
      stroke-width="2.5"
    />
    <path fill="#fff2ce" d="m34 81 16 15 16-15-6 29H40Z" />
    <path fill="#c74338" d="M50 91c-21-20-27 15-1 3 21 15 24-20 1-3Z" />
    <path
      :fill="fur[0]"
      stroke="#542e35"
      stroke-width="2.5"
      d="M12 46 14 16q0-5 5-3l20 13q12-3 23 0l19-13q5-2 5 5l2 28C104 80 70 85 50 85S-1 80 12 46Z"
    />
    <path fill="#f69780" d="m19 22-1 18 12-10Zm62 0 1 18-12-10Z" />
    <path
      :fill="fur[1]"
      d="M39 26q5 13 7 0l2-1q2 23 6 0h2q1 12 6 1-12-4-23 0M11 48l14 3-16 2Zm-2 10 15-1-15 6Zm80-10-13 3 15 2Zm2 10-15-1 15 6Z"
    />
    <path fill="#fff4d5" d="M49 43C40 45 47 62 18 65 18 87 82 88 82 65 53 62 61 45 49 43Z" />
    <path stroke="#e87664" stroke-width="6" d="M24 64h8m36 0h8" />
    <path v-if="happy" stroke="#442938" stroke-width="3.5" d="M25 55q5-10 12 0m26 0q6-10 12 0" />
    <g v-else class="orch-blink">
      <g v-for="x in [31, 69]" :key="x">
        <ellipse :cx="x" cy="54" rx="4.2" ry="5.6" fill="#3d2630" />
        <circle :cx="x + 1" cy="52" r="1.4" fill="#fff5c7" />
      </g>
    </g>
    <path d="m46 62 4 4 4-4Z" fill="#854137" stroke="#854137" stroke-width="2" />
    <path d="M42 67q4 7 8-1 5 8 9 1" stroke="#542e35" stroke-width="2.3" />
    <path d="M2 60l14 2M3 73l14-5m81-8-14 2m13 11-14-5" stroke="#542e35" stroke-width="1.8" />
    <g v-if="hat === 'straw'" transform="rotate(-5 50 24)">
      <path d="M23 20C20-6 79-7 77 20Z" fill="#f8bc63" stroke="#65352a" stroke-width="2" />
      <path d="M23 12q27 4 54 0v9H23Z" fill="#c34236" />
      <ellipse cx="50" cy="23" rx="46" ry="6.3" fill="#ffda87" stroke="#65352a" stroke-width="2" />
      <path d="M14 23h69M35 8h18" stroke="#de943f" stroke-width="2" stroke-dasharray="5 4" />
      <path fill="#448154" d="M75 18Q77 3 93 10 84 19 75 18" />
      <circle cx="74" cy="17" r="5" fill="#dc4b3a" />
    </g>
    <g v-else-if="hat === 'chef'" transform="rotate(6 50 23)">
      <path
        fill="#fff9de"
        stroke="#6c4141"
        stroke-width="2"
        d="M30 29V20Q15 10 34 6q5-10 19-3 8-4 13 4 20-1 4 15v7Z"
      />
      <path stroke="#debc8d" stroke-width="2.5" d="M32 22h36m-26-5-2-6m16 6 3-7" />
    </g>
    <g v-else-if="hat === 'cap'">
      <path
        d="M19 13q30-23 62 0l-7 11H26Z"
        :fill="scarf || '#315f69'"
        stroke="#593338"
        stroke-width="2.5"
      />
      <path d="M22 21h54Q45 39 22 21" fill="#2c384c" />
      <circle cx="50" cy="13" r="5" fill="#ffd363" />
    </g>
  </svg>
</template>

<style scoped>
@keyframes orch-blink {
  0%,
  92%,
  100% {
    transform: scaleY(1);
  }
  96% {
    transform: scaleY(0.08);
  }
}
@media (prefers-reduced-motion: no-preference) {
  .orch-blink {
    transform-origin: 50px 54px;
    animation: orch-blink 5s infinite;
  }
}
</style>
