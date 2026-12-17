<script setup lang="ts">
defineProps<{ minutes: number; large?: boolean }>()
</script>

<template>
  <g class="cw-dial">
    <circle r="50" fill="#653a2e" stroke="#f6c776" stroke-width="2" />
    <circle r="46.5" fill="#fff0c5" stroke="#b47c45" stroke-width="1.5" />
    <circle r="30" fill="#f7d99a" stroke="#cd9b56" />
    <g
      v-if="large"
      fill="#423130"
      text-anchor="middle"
      font-size="7.7"
      font-family="Georgia,serif"
      font-weight="bold"
    >
      <text
        v-for="n in 12"
        :key="n"
        :x="35.4 * Math.sin((n * Math.PI) / 6)"
        :y="2.7 - 35.4 * Math.cos((n * Math.PI) / 6)"
        >{{ n }}</text
      >
    </g>
    <path
      v-for="i in large ? 60 : 12"
      :key="i"
      :transform="'rotate(' + i * (large ? 6 : 30) + ')'"
      :d="large && i % 5 ? 'M0 -44v2' : 'M0 -45v5'"
      stroke="#6a4132"
      :stroke-width="large ? 1.3 : 3.3"
    />
    <path
      d="M-3 7L-3 -18L0 -28L3 -18L3 7Z"
      fill="#173947"
      class="cw-hand"
      :style="{ transform: 'rotate(' + minutes / 2 + 'deg)' }"
    />
    <path
      d="M-1.7 11L-1.7 -31L0 -40L1.7 -31L1.7 11Z"
      :stroke-width="large ? 0 : 1.4"
      stroke="#a13e2a"
      fill="#a13e2a"
      class="cw-hand"
      :style="{ transform: 'rotate(' + minutes * 6 + 'deg)' }"
    />
    <circle r="4" fill="#cf8b3b" stroke="#543831" stroke-width="1.3" />
    <circle r="1.7" fill="#fff5ad" />
  </g>
</template>
<style scoped>
.cw-hand {
  transform-origin: 0 0;
  transition: transform 0.55s cubic-bezier(0.21, 1.35, 0.5, 1);
}
@media (prefers-reduced-motion: reduce) {
  .cw-hand {
    transition: none;
  }
}
</style>
