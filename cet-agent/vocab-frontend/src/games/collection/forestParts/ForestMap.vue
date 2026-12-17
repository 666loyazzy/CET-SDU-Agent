<script setup lang="ts">
import { computed } from 'vue'
import ForestBird from './ForestBird.vue'
import type { StageProps } from '../stageKit'

const props = defineProps<Pick<StageProps, 'order' | 'selected' | 'index' | 'passed'>>()
const points = computed(() =>
  props.selected.map((id) => {
    const slot = props.order.indexOf(id)
    return { x: slot % 2 === 0 ? 150 : 450, y: slot < 2 ? 55 : 165 }
  })
)

const curves = computed(() =>
  points.value.slice(1).map((point, i) => {
    const prev = points.value[i]
    const cx = prev.x === point.x ? (prev.x === 150 ? 257 : 343) : 300
    const cy = prev.y === point.y ? (prev.y === 55 ? 8 : 212) : 110
    return 'M' + prev.x + ' ' + prev.y + ' Q' + cx + ' ' + cy + ' ' + point.x + ' ' + point.y
  })
)
const last = computed(() => points.value[points.value.length - 1])
</script>

<template>
  <svg class="forest-map" viewBox="0 0 600 220" preserveAspectRatio="none" aria-hidden="true">
    <path
      d="M0 0 H437 Q282 62 293 156 Q289 200 152 220 H0Z M458 220 Q602 74 557 0 H600 V220Z"
      fill="#b4c38f"
      opacity=".55"
    />
    <g fill="none" stroke="#688153" opacity=".34">
      <path
        v-for="n in 6"
        :key="n"
        d="M-4 180 Q114 180 97 113 Q112 21 210 19 T300 -95 M392 284 Q296 187 401 149 T606 72"
        :transform="'translate(' + 9 * n + ' ' + 11 * n + ')'"
      />
    </g>
    <path
      d="M288 -24 Q202 41 285 60 Q346 66 296 101 Q253 137 329 164 Q407 187 378 240"
      stroke="#f7efc8"
      stroke-width="24"
      fill="none"
    />
    <path
      d="M288 -24 Q202 41 285 60 Q346 66 296 101 Q253 137 329 164 Q407 187 378 240"
      stroke="#8dbeb8"
      stroke-width="18"
      fill="none"
    />
    <path d="M0 113 H600 M200 0 V240 M400 0 V240" stroke="#88764e" stroke-width="1" opacity=".17" />
    <g fill="#659263" opacity=".63">
      <path
        v-for="n in 24"
        :key="n"
        :transform="'translate(' + ((n * 313) % 600) + ' ' + ((n * n * 157) % 214) + ')'"
        d="M-7 0 L0 -14 L7 0Z M-1 0 H1 V4 H-1Z"
      />
    </g>
    <path
      v-if="index === 0"
      d="M-40 90 Q85 191 189 118 T374 85 T641 161"
      fill="none"
      stroke="#795b37"
      stroke-dasharray="7 6"
      stroke-width="2.5"
    />
    <g v-else>
      <g v-for="curve in curves" :key="curve">
        <path :d="curve" fill="none" stroke="#fff7d7" stroke-width="8" />
        <path
          :d="curve"
          fill="none"
          :stroke="passed ? '#13694d' : '#be5428'"
          stroke-width="4"
          stroke-dasharray="8 5"
          class="forest-map-curve"
        />
      </g>
    </g>
  </svg>
  <svg
    v-if="index === 3 && last"
    viewBox="-85 -104 190 126"
    class="forest-map-flyer"
    :style="{ left: (last.x === 150 ? 45 : 55) + '%', top: (last.y === 55 ? 26 : 74) + '%' }"
    aria-hidden="true"
  >
    <ForestBird flying :transform="last.x === 150 ? '' : 'translate(10 0) scale(-1 1)'" />
  </svg>
</template>

<style scoped>
.forest-map {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  pointer-events: none;
}
.forest-map-flyer {
  position: absolute;
  transform: translate(-50%, -50%);
  width: clamp(38px, 9cqi, 75px);
  pointer-events: none;
}
@media (prefers-reduced-motion: no-preference) {
  .forest-map-curve {
    animation: forest-map-route 3s linear infinite;
  }
  .forest-map-flyer {
    transition:
      left 0.56s,
      top 0.56s;
  }
  @keyframes forest-map-route {
    to {
      stroke-dashoffset: -52;
    }
  }
}
</style>
