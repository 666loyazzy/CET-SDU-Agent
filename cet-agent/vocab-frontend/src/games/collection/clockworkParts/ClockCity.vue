<script setup lang="ts">
import { computed, useId } from 'vue'
import ClockGear from './ClockGear.vue'
import ClockDial from './ClockDial.vue'

const props = defineProps<{ index: number; solved: boolean; ending: boolean }>()
const id = 'cw-city-' + useId()
const paint = (name: string) => 'url(#' + id + name + ')'
const sky = [
  ['#14253f', '#37627b', '#fba261'],
  ['#275875', '#79bcb9', '#f8c571'],
  ['#223245', '#34636c', '#d1914f'],
  ['#143556', '#407399', '#aedfc3'],
  ['#352b49', '#845268', '#feae62'],
  ['#292341', '#994e51', '#ee9958'],
  ['#0b2b39', '#246771', '#72b9a4'],
  ['#191835', '#4f467b', '#f78c5e'],
  ['#0f1936', '#193b60', '#498fa0'],
  ['#446886', '#ffab6e', '#fff4aa']
]
const palette = computed(() => sky[props.ending ? 9 : props.index])
const houses = Array.from({ length: 28 }, (_, i) => ({
  x: i * 41 - 28,
  y: 85 + ((i * 47) % 55),
  h: 4 + ((i * 17) % 22),
  odd: i % 2
}))
</script>

<template>
  <g class="cw-city">
    <defs>
      <linearGradient :id="id + 'sky'" x2="0" y2="1"
        ><stop v-for="(c, i) in palette" :key="i" :offset="i / 2" :stop-color="c"
      /></linearGradient>
      <linearGradient :id="id + 'rail'" x2="0" y2="1"
        ><stop stop-color="#f3c77c" /><stop offset=".42" stop-color="#b76e42" /><stop
          offset=".45"
          stop-color="#714334" /><stop offset="1" stop-color="#362b35"
      /></linearGradient>
      <linearGradient :id="id + 'haze'"
        ><stop stop-color="#0c1f2c" stop-opacity=".75" /><stop
          offset=".29"
          stop-color="#0c1f2c"
          stop-opacity="0" /><stop offset=".71" stop-color="#0c1f2c" stop-opacity="0" /><stop
          offset="1"
          stop-color="#0c1f2c"
          stop-opacity=".75"
      /></linearGradient>
      <radialGradient :id="id + 'halo'"
        ><stop stop-color="#fff2a7" stop-opacity=".75" /><stop
          offset="1"
          stop-color="#ffd687"
          stop-opacity="0"
      /></radialGradient>
      <pattern :id="id + 'lit'" width="10" height="16" patternUnits="userSpaceOnUse"
        ><path d="M1 11V5a2 2 0 0 1 4 0v6Z" fill="#ffc276" /><path d="M1 11h4" stroke="#cb7a42"
      /></pattern>
      <pattern :id="id + 'dim'" width="18" height="22" patternUnits="userSpaceOnUse"
        ><path d="M1 15V5a2 2 0 0 1 4 0v10ZM9 15V5a2 2 0 0 1 4 0v10Z" fill="#7aa5a2" opacity=".44"
      /></pattern>
      <g :id="id + 'tower'">
        <path
          d="M-21 163V47L-29 42H-21L-14 16L-10 17L0 -13L10 17L14 16L21 42H29L21 47V163"
          fill="#1a3447"
          stroke="#b37b4f"
          stroke-width="2"
        />
        <path
          d="M0 -20V-32H14L0 -25M-26 52H26M-23 88H23M-23 92H23"
          fill="#d48b41"
          stroke="#cb8c55"
          stroke-width="2"
        />
        <path d="M-15 160V103Q0 85 15 103V160" :fill="paint('lit')" />
        <ClockDial transform="translate(0 70) scale(.32)" :minutes="ending ? 720 : 719" />
      </g>
      <g :id="id + 'ship'" stroke="#422f2c">
        <path d="M-42 3L-55 -17L-36 -10H-32V8L-55 16Z" fill="#d28845" />
        <ellipse rx="47" ry="18" fill="#edac57" />
        <path
          d="M-46 -3Q0 -16 46 -3 M-46 1Q0 14 46 1 M-24 16L-18 24H13L23 16 M-32 -13Q-44 0 -32 13M30 -14Q42 0 30 14"
          fill="none"
          stroke="#985136"
          stroke-width="2"
        />
        <path d="M-21 22H16L10 29H-11Z" fill="#844632" />
        <circle r="6" fill="#f9db87" />
      </g>
    </defs>
    <rect width="1080" height="220" :fill="paint('sky')" />
    <g v-if="!ending" fill="#ffe0a6">
      <circle
        v-for="n in 53"
        :key="n"
        :cx="(n * 157) % 1080"
        :cy="(n * 91) % 115"
        :r="0.45 + (n % 3) * 0.37"
        :opacity="0.32 + (n % 4) * 0.17"
      />
    </g>
    <g :transform="ending ? 'translate(540 69)' : 'translate(711 48)'">
      <circle r="131" :fill="paint('halo')" /><circle :r="ending ? 37 : 23" fill="#fff1ab" />
      <path v-if="!ending" d="M-16 -17A24 24 0 0 0 20 11A23 23 0 0 1 -16 -17Z" fill="#f4c579" />
    </g>
    <g fill="#ffc29b" opacity=".35">
      <path
        d="M-50 61Q16 49 72 53T161 43Q192 35 219 47Q280 41 319 51L433 61Z M616 73L681 65Q730 53 750 60Q816 36 871 54Q945 50 980 63L1110 71Z"
      />
      <path d="M100 74H239L294 66H338L457 77ZM634 40L748 36L768 30Q802 24 856 39Z" />
    </g>
    <path
      d="M0 86Q64 41 123 82T263 88L355 51L422 91L568 75L646 92L746 54L858 83L935 65L1080 78V207H0Z"
      fill="#193448"
      opacity=".45"
    />
    <path
      d="M0 95Q109 55 198 105L253 71L334 98Q414 68 475 107L614 82L718 97L801 72L850 98L1021 66L1080 100V190H0Z"
      fill="#2d4754"
      opacity=".76"
    />
    <g transform="translate(360 44) scale(.74)"
      ><use :href="'#' + id + 'ship'" class="cw-ship"
    /></g>
    <g transform="translate(833 40) scale(-.53 .53)"
      ><use :href="'#' + id + 'ship'" class="cw-ship"
    /></g>
    <g
      v-for="(house, i) in houses"
      :key="house.x"
      :transform="'translate(' + house.x + ' ' + house.y + ')'"
    >
      <path :d="'M0 5L15 -' + house.h + 'L42 3V112H0Z'" :fill="house.odd ? '#22384b' : '#15303c'" />
      <path d="M33 2V-15H38V2 M0 2H42" fill="#183546" stroke="#926142" stroke-width="1.3" />
      <rect
        x="3"
        y="7"
        width="36"
        height="80"
        :fill="paint(house.odd || i % 3 === 0 || solved ? 'lit' : 'dim')"
        :opacity="solved ? 0.92 : 0.57"
      />
    </g>
    <use :href="'#' + id + 'tower'" transform="translate(282 35)" />
    <use :href="'#' + id + 'tower'" transform="translate(769 54) scale(.84)" />
    <path d="M0 174Q96 159 211 174T413 174T642 174T834 174T1080 174V220H0Z" fill="#126074" />
    <g stroke="#ffce71" stroke-width="1.8" opacity=".68">
      <path
        v-for="n in 35"
        :key="n"
        :d="'M' + ((n * 179) % 1080) + ' ' + (175 + ((n * 7) % 44)) + 'h' + (((n * 5) % 34) + 5)"
      />
    </g>
    <rect width="1080" height="220" :fill="paint('haze')" />
    <g
      v-for="sign in [1, -1]"
      :key="sign"
      :transform="sign === 1 ? '' : 'translate(1080) scale(-1 1)'"
    >
      <path d="M0 -2H288L211 32L168 75L154 220H0Z" fill="#142630" />
      <path
        d="M203 -8L109 102V220H145V94Q163 31 285 0H252Q174 26 148 61L209 -8Z"
        :fill="paint('rail')"
        stroke="#764931"
        stroke-width="3"
      />
      <path
        d="M156 120Q160 35 320 -3M128 32L108 56"
        stroke="#ecac5a"
        fill="none"
        stroke-width="2.5"
      />
      <g transform="translate(145 165) scale(1.74)"
        ><ClockGear color="#ad6c3a" class="cw-spin" :teeth="22"
      /></g>
      <g transform="translate(48 80) scale(1.06)"><ClockGear color="#814b31" class="cw-turn" /></g>
      <g transform="translate(205 75) scale(.58)"
        ><ClockGear color="#d69347" class="cw-turn" :teeth="12"
      /></g>
      <path
        d="M174 -5Q246 86 360 -8M0 0Q168 106 354 -8"
        fill="none"
        stroke="#253342"
        stroke-width="2.4"
      />
      <g :transform="'translate(' + (index === 1 ? 392 : 371) + ' 0)'">
        <path d="M0 0V43" stroke="#26333a" stroke-width="2" />
        <circle cy="55" r="42" :fill="paint('halo')" />
        <path
          d="M-10 46L0 37L10 46L6 66L0 71L-6 66Z"
          fill="#794335"
          stroke="#472d24"
          stroke-width="1.8"
        />
        <path d="M-7 48H7L4 62H-4Z" fill="#ffea90" /><path d="M0 48V62" stroke="#dd8c42" />
      </g>
      <path d="M0 201H316L395 183H540V220H0Z" fill="#122834" />
      <path d="M0 200H316L395 182H540" fill="none" stroke="#965735" stroke-width="6" />
      <path d="M0 198H316L395 180H540" fill="none" stroke="#edbb6c" stroke-width="2" />
      <g transform="translate(325 222) scale(1.08)"
        ><ClockGear class="cw-turn" color="#825236" :teeth="20"
      /></g>
    </g>
  </g>
</template>
<style scoped>
.cw-spin {
  animation: cw-orbit 48s linear infinite;
}
.cw-turn {
  animation: cw-orbit 27s linear reverse infinite;
}
.cw-ship {
  animation: cw-drift 13s ease-in-out infinite alternate;
}
@keyframes cw-orbit {
  to {
    transform: rotate(360deg);
  }
}
@keyframes cw-drift {
  from {
    transform: translate(-16px, 0);
  }
  to {
    transform: translate(23px, -6px);
  }
}
@media (prefers-reduced-motion: reduce) {
  .cw-city * {
    animation: none !important;
  }
}
</style>
