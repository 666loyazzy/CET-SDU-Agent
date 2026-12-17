<script setup lang="ts">
import ForestSite from './ForestSite.vue'

defineProps<{ label: string }>()
</script>

<template>
  <svg viewBox="0 0 104 76" class="forest-record" aria-hidden="true">
    <rect
      x="2"
      y="2"
      width="100"
      height="72"
      rx="6"
      stroke="#a48858"
      fill="#efe4b9"
      stroke-width="3"
      stroke-dasharray="4 3"
    />
    <rect
      x="8"
      y="8"
      width="88"
      height="60"
      :fill="label.includes('冬天') ? '#b0c7c7' : label.includes('秋天') ? '#ffd292' : '#bad6c8'"
    />
    <circle :cx="label.includes('春天') ? 68 : 31" cy="26" r="13" fill="#fff7c0" />
    <path d="M8 45 Q24 27 41 41 Q56 20 96 38 V68 H8Z" fill="#6e9886" />
    <ForestSite
      v-if="label.includes('林区')"
      site="松树林"
      transform="translate(16 12) scale(.76)"
    />
    <ForestSite
      v-else-if="label.includes('河道')"
      site="溪边"
      transform="translate(14 13) scale(.75)"
    />
    <g v-else>
      <path d="M8 44 H96 V68 H8Z" fill="#57909b" />
      <path
        d="M15 55 H46 M21 61 H31 M49 52 H58 M56 62 H74 M75 57 H90"
        stroke="#fffad3"
        stroke-width="2.4"
      />
    </g>
    <g v-if="label.includes('冬天')" stroke="#f4faf3" stroke-width="2.5">
      <path
        v-for="n in 3"
        :key="n"
        :transform="'translate(' + (n * 28 - 2) + ' ' + (n === 2 ? 27 : 39) + ')'"
        d="M0 -9 V9 M-8 -5 L8 5 M-8 5 L8 -5"
      />
    </g>
    <g v-if="label.includes('一月')">
      <rect x="47" y="22" width="37" height="36" rx="4" fill="#fff3d4" />
      <path d="M47 26 H84" stroke-width="9" stroke="#bf6442" />
      <text x="65" y="50" text-anchor="middle" font-size="21" font-weight="bold" fill="#193f43">
        01
      </text>
    </g>
    <g v-if="label.includes('春天')" fill="#ffd0c4">
      <circle
        v-for="n in 5"
        :key="n"
        :cx="28 + Math.sin(1.257 * n) * 8"
        :cy="34 + Math.cos(1.257 * n) * 8"
        r="6.5"
      />
      <circle cx="28" cy="34" r="5" fill="#fbb958" />
    </g>
    <path
      v-if="label.includes('秋天')"
      d="M21 50 Q18 27 40 18 Q48 39 21 50 M68 51 Q58 30 82 21 Q89 35 68 51"
      fill="#e97e36"
    />
  </svg>
</template>

<style scoped>
.forest-record {
  width: clamp(54px, 12cqi, 96px);
  flex: none;
}
</style>
