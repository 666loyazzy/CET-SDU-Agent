<script setup lang="ts">
import ClockBird from './ClockBird.vue'
import ClockDial from './ClockDial.vue'
import ClockGear from './ClockGear.vue'
// Keep a single SVG root so each scene can scale the 60-unit emblem around its pivot.
defineProps<{ index: number; option: number; active?: boolean }>()
const wax = ['#cd4c39', '#e4a92d', '#fffbe6', '#438fcd']
</script>

<template>
  <g
    class="cw-glyph"
    :class="{ 'cw-on': active }"
    fill="#ffd887"
    stroke="#52382a"
    stroke-width="2.2"
    stroke-linejoin="round"
    stroke-linecap="round"
  >
    <ClockBird v-if="index === 0" transform="scale(.355)" :rings="option + 2" />
    <g v-else-if="index === 1 && option === 0">
      <path d="M-8 -20L0 -28L8 -20M-8 17L-17 26M8 17L17 26M-12 23H12" fill="none" />
      <rect x="-20" y="-20" width="40" height="40" rx="8" fill="#bc593d" />
      <path d="M-16 -14H16V0H-16Z" fill="#99dbd8" /><path d="M0 -14V0M-17 5H17" fill="none" />
      <circle v-for="x in [-11, 11]" :key="x" :cx="x" cy="12" r="3.7" fill="#fff6b4" />
    </g>
    <g v-else-if="(index === 1 && option === 1) || (index === 7 && option === 2)" class="cw-bell">
      <circle cy="-19" r="6" /><circle cy="16" r="7" fill="#b55748" />
      <path d="M-21 15 Q-15 7 -15 -4 A15 15 0 0 1 15 -4 Q15 7 21 15Z" />
      <path d="M-11 0Q-11 -11 -4 -12" fill="none" stroke="#fffcce" stroke-width="3" />
      <rect x="-23" y="12" width="46" height="6" rx="3" fill="#d79146" />
      <path d="M-21 -8L-24 -3M21 -8L24 -3" stroke="#b64e32" stroke-width="3" />
    </g>
    <g v-else-if="index === 1 && option === 2">
      <path d="M-4 -15V-24H7V-15" fill="#cb634a" />
      <path d="M-13 -4V-15H14V-4M-15 -15H16M-20 -4H20V7H-20Z" fill="#fff1bd" />
      <path d="M-26 6H26L16 18H-16Z" fill="#317683" />
      <path d="M-5 -10H6M-13 1h4m6 0h5m6 0h4M-23 23Q-15 19 -8 23T7 23T22 23" fill="none" />
    </g>
    <g v-else-if="index === 1">
      <path d="M-20 -9V15Q0 26 20 15V-9" fill="#d96447" />
      <path d="M-19 -6L-10 16L0 -3L10 16L19 -6" stroke="#ffd886" fill="none" />
      <ellipse cy="-8" rx="21" ry="8" fill="#fff3cc" />
      <path d="M-21 -21L8 -8 M17 -24L-6 -6" stroke-width="4" />
      <circle cx="8" cy="-8" r="3.3" /><circle cx="-6" cy="-6" r="3.3" />
    </g>
    <g v-else-if="index === 2 && option === 0">
      <path d="M-17 -1L-22 -24L-8 -13H8L22 -24L17 -1L23 7L0 23L-23 7Z" fill="#e57638" />
      <path d="M-19 4L-2 12H2L19 4L0 22Z" fill="#ffe9bc" />
      <path d="M-11 -1L-7 2M11 -1L7 2M-3 13H3L0 16Z" fill="#462d25" stroke-width="3" />
    </g>
    <g v-else-if="index === 2 && option === 1">
      <path
        d="M-13 -3C-29 -32 -11 -36 -4 -6H4C11 -36 29 -32 13 -3C39 31 -39 31 -13 -3Z"
        fill="#fff1cf"
      />
      <path d="M-14 -18L-10 -9 M14 -18L10 -9M-2 13H2L0 15Z" stroke="#cc7b58" stroke-width="3.2" />
      <path d="M-8 5v3 M8 5v3" stroke-width="3.4" />
    </g>
    <g v-else-if="index === 2 && option === 2">
      <path d="M-21 -21L-8 -16Q0 -21 8 -16L21 -21L20 1Q21 23 0 23T-20 1Z" fill="#b4774d" />
      <g v-for="x in [-9, 9]" :key="x" :transform="'translate(' + x + ' -2)'">
        <circle r="10" fill="#ffedbd" /><circle r="4" fill="#263e46" />
      </g>
      <path d="M-4 6H4L0 13Z M-7 15L-5 17M7 15L5 17" />
    </g>
    <g v-else-if="index === 2">
      <g v-for="x in [1, -1]" :key="x" :transform="'scale(' + x + ' 1)'">
        <path d="M0 1Q26 -35 24 -8L20 1Q26 11 7 17Z" fill="#f5c16c" />
        <path d="M0 -6L7 -19L11 -21M2 2L17 -6M4 5L14 9" fill="none" />
        <circle cx="16" cy="-9" r="3" fill="#457682" />
      </g>
      <ellipse rx="4" ry="16" />
    </g>
    <ClockDial v-else-if="index === 3" :minutes="550 + 5 * option" transform="scale(.53)" />
    <g v-else-if="index === 4 && option === 0" fill="none">
      <circle r="23" fill="#eba953" /><circle r="18" fill="#fff1c1" />
      <path v-for="n in 8" :key="n" :transform="'rotate(' + 45 * n + ')'" d="M0 0V-18" />
      <circle r="6" fill="#ac4a3a" />
    </g>
    <g v-else-if="index === 4 && option === 1">
      <path
        d="M-8 -20Q-6 -2 11 1Q-5 4 -8 23Q-11 4 -25 1Q-10 -2 -8 -20Z M15 -22L18 -14L25 -11L18 -8L15 0L12 -8L5 -11L12 -14Z M16 8L20 13L16 19L12 13Z"
      />
    </g>
    <g v-else-if="index === 4 && option === 2" fill="none" stroke="#296979" stroke-width="4">
      <path d="M-22 -8H-1A7 7 0 1 0 -8 -15 M-16 1H17A6 6 0 1 0 11 -5 M-23 10H6A6 6 0 1 1 0 16" />
    </g>
    <g v-else-if="index === 4">
      <path d="M-17 6A8 8 0 0 1 -16 -10A13 13 0 0 1 9 -13A10 10 0 0 1 16 6Z" fill="#98c7c5" />
      <path
        d="M-11 12L-16 21M2 12L-3 21M15 12L10 21"
        fill="none"
        stroke="#297889"
        stroke-width="4"
      />
    </g>
    <g v-else-if="index === 5" :transform="active ? 'rotate(0)' : 'rotate(16)'">
      <path d="M-16 -18V17C-16 27 16 27 16 17V-18" :fill="wax[option]" />
      <path
        v-for="j in 10"
        :key="j"
        :transform="'translate(0 ' + (j * 2.85 - 15) + ')'"
        d="M-15 0Q0 7 15 0"
        fill="none"
        stroke-width="1.2"
        opacity=".55"
      />
      <ellipse cy="-18" rx="16" ry="6" :fill="wax[option]" /><ellipse
        cy="-18"
        rx="8"
        ry="3"
        fill="#46352c"
      />
      <path d="M-9 -10V15" stroke="#fff" stroke-width="3.5" opacity=".5" />
    </g>
    <g v-else-if="index === 6 && option === 0" fill="#d89342">
      <path d="M-10 12V-16L16 -22V5H12V-12L-6 -8V12Z" />
      <ellipse cx="-13" cy="13" rx="9" ry="6" /><ellipse cx="9" cy="7" rx="9" ry="6" />
    </g>
    <g v-else-if="index === 6 && option === 1">
      <rect x="-24" y="-16" width="48" height="34" rx="5" fill="#ffeac0" />
      <circle cx="-10" cy="-3" r="6" fill="#6ab2ad" />
      <path d="M-19 12Q-10 -4 -1 12Z" fill="#4f9598" /><path
        d="M4 -6H17M4 2H17M4 10H12M0 -21V-14"
      />
    </g>
    <g v-else-if="index === 6 && option === 2">
      <rect x="-21" y="-17" width="42" height="37" rx="4" fill="#fff4c4" />
      <path d="M-20 -7H20M-11 -21V-13M11 -21V-13M-6 -7V20M6 -7V20M-20 7H20" fill="none" />
      <circle cx="12" r="4" fill="#aa4435" stroke="none" />
    </g>
    <g v-else-if="index === 6" fill="#4b9c9e">
      <path d="M-24 -16H10V-5H-24Z M-24 6H22V17H-24Z M-14 -22V22" />
      <path d="M-8 -11H5M-8 11H13" stroke="#fff1a0" stroke-width="3" />
    </g>
    <g
      v-else-if="(index === 7 && option === 0) || (index === 8 && option === 2)"
      transform="rotate(40)"
    >
      <path d="M-3 -6H3V10H11V15H7V19H11V23H-3Z" />
      <path d="M0 -22C-16 -33 -22 -9 -6 -7Q0 1 6 -7C22 -9 16 -33 0 -22Z" />
      <circle cy="-15" r="5.6" fill="#315565" />
    </g>
    <ClockBird v-else-if="index === 7 && option === 1" transform="scale(.345)" :flying="active" />
    <g v-else-if="index === 7">
      <path d="M-21 0L-17 -19H17L21 0Z" fill="#b55d42" />
      <path d="M-20 4L-12 -3H12L20 4Z" fill="#fff9cb" />
      <rect x="-21" y="4" width="42" height="17" rx="3" fill="#be6945" />
      <path d="M-5 6H5V14H-5Z M-17 18H17" />
      <ClockGear
        transform="translate(0 -10) scale(.16)"
        color="#ffe492"
        stroke="none"
        :teeth="10"
      />
    </g>
    <g v-else-if="option === 0">
      <path
        d="M-17 14Q-21 -5 0 -16L-2 -8L5 -18Q16 -23 24 -24Q21 -3 12 2L3 3L8 6Q-1 16 -17 14Z"
        fill="#fff6c2"
      />
      <path d="M-22 23L15 -16M-11 11L-1 9M1 -2L10 -5M-9 8L-10 1" fill="none" />
    </g>
    <path
      v-else
      d="M9 -22A23 23 0 1 0 23 10A20 20 0 0 1 9 -22Z M16 -15L19 -9L24 -7L19 -4L16 2L13 -4L7 -7L13 -9Z"
    />
  </g>
</template>
<style scoped>
.cw-on .cw-bell {
  animation: cw-peal 0.55s ease;
  transform-origin: 0 -18px;
}
@keyframes cw-peal {
  20% {
    transform: rotate(18deg);
  }
  65% {
    transform: rotate(-14deg);
  }
}
@media (prefers-reduced-motion: reduce) {
  .cw-on .cw-bell {
    animation: none;
  }
}
</style>
