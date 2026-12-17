<script setup lang="ts">
import { useId } from 'vue'
import ClockGear from './ClockGear.vue'
withDefaults(defineProps<{ rings?: number; singing?: boolean; flying?: boolean }>(), { rings: 5 })
const brass = 'cw-bird-' + useId()
</script>

<template>
  <g
    class="cw-bird"
    :class="{ 'cw-flying': flying }"
    :fill="'url(#' + brass + ')'"
    stroke="#542d27"
    stroke-width="2"
    stroke-linejoin="round"
  >
    <defs>
      <linearGradient :id="brass" x2=".3" y2="1">
        <stop stop-color="#fff3a2" /><stop offset=".42" stop-color="#f6ba57" /><stop
          offset=".68"
          stop-color="#d48136"
        /><stop offset="1" stop-color="#8e4a35" />
      </linearGradient>
    </defs>
    <path d="M-13 34L-9 56l-8 10h18m14-34L9 56l-3 10h16" fill="none" stroke-width="7" />
    <path
      d="M-13 34L-9 56l-8 10h18m14-34L9 56l-3 10h16"
      fill="none"
      stroke="#eca053"
      stroke-width="3.5"
    />
    <path d="M18 23Q61 52 80 43L49 19L86 23Q55 -7 29 -6Z" />
    <path d="M28 16L68 35L47 17L66 17L38 4Z" fill="#226274" />
    <path d="M-43 -30L-13 -33Q-19 -9 15 -6Q51 -3 44 23Q35 46 -3 45Q-45 43 -42 5Z" />
    <path d="M-35 6Q-27 43 16 38" stroke="#ffdb77" stroke-width="2.5" fill="none" />
    <path d="M-50 -54L-78 -43L-49 -43Z" fill="#ffcf6d" />
    <path
      d="M-50 -42L-74 -42L-52 -33Z"
      fill="#bb7036"
      :transform="singing ? 'rotate(-19 -51 -42)' : undefined"
    />
    <path d="M-54 -35Q-68 -64 -37 -68L-7 -79L-18 -66L3 -68L-15 -55Q-7 -34 -21 -27Z" />
    <path d="M-54 -50Q-39 -68 -21 -56L-13 -45Q-25 -33 -55 -43Z" fill="#274956" />
    <circle cx="-40" cy="-49" r="11" /><circle cx="-40" cy="-49" r="7" fill="#173840" />
    <circle cx="-41" cy="-50" r="3.7" :fill="singing ? '#fffcb4' : '#6effec'" stroke="none" />
    <circle cx="-43" cy="-52" r="1.7" fill="#fff" stroke="none" />
    <g transform="rotate(-6 -27 -13)" stroke-width="1.9">
      <path
        v-for="n in rings"
        :key="n"
        :transform="'translate(0 ' + (3 - n) * 7 + ')'"
        d="M-45 -12 Q-26 -9 -12 -12L-12 -17Q-26 -14 -45 -17Z"
        fill="#efffff"
        stroke="#3a494e"
      />
    </g>
    <g class="cw-wing">
      <path
        d="M-14 8Q-9 -11 16 -14Q46 -18 70 -37Q66 -17 55 -11L70 -15Q60 3 46 9L59 8Q43 32 13 33Q-22 33 -14 8Z"
      />
      <path
        d="M12 5Q45 0 59 -23L29 -13Z M19 14Q46 11 56 -5L25 3Z M20 23Q42 22 46 15L24 17Z"
        fill="#256376"
        stroke-width="1.2"
      />
      <circle cx="9" cy="10" r="19" fill="#234652" stroke="#fff1a8" />
      <ClockGear
        transform="translate(9 10) scale(.34)"
        :teeth="12"
        color="#efb64b"
        stroke="none"
        :class="{ 'cw-bird-spin': singing }"
      />
      <circle cx="9" cy="10" r="3" fill="#7ae3de" />
    </g>
    <g
      v-if="singing"
      fill="none"
      stroke="#fff1ab"
      stroke-width="3.5"
      stroke-linecap="round"
      class="cw-song"
    >
      <path d="M-91 -55Q-101 -43 -91 -31 M-102 -61Q-119 -43 -102 -25" />
    </g>
  </g>
</template>

<style scoped>
.cw-flying .cw-wing {
  animation: cw-flap 0.9s ease-in-out infinite alternate;
  transform-origin: 8px 12px;
}
.cw-bird-spin {
  animation: cw-bird-turn 10s linear infinite;
}
.cw-song {
  animation: cw-sing 1.2s ease-in-out infinite alternate;
}
@keyframes cw-bird-turn {
  from {
    transform: translate(9px, 10px) rotate(0) scale(0.34);
  }
  to {
    transform: translate(9px, 10px) rotate(360deg) scale(0.34);
  }
}
@keyframes cw-sing {
  to {
    opacity: 0.25;
    transform: translateX(-5px);
  }
}
@keyframes cw-flap {
  from {
    transform: rotate(12deg);
  }
  to {
    transform: rotate(-45deg);
  }
}
@media (prefers-reduced-motion: reduce) {
  .cw-bird * {
    animation: none !important;
  }
}
</style>
