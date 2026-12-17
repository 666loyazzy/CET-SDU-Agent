<script setup lang="ts">
import { computed, useId } from 'vue'
import CinemaFrame from './CinemaFrame.vue'

const props = defineProps<{
  chapter: number
  shot: number
  passed: boolean
  finale: boolean
}>()

// The court fills up as the six reels are restored. Each chapter is later at dusk.
const twilight = [
  ['#56559b', '#dc839c', '#ffd396'],
  ['#484381', '#c9688e', '#ffb881'],
  ['#39346c', '#a35583', '#ffb070'],
  ['#2b2b66', '#7e4778', '#fc9671'],
  ['#222354', '#553871', '#d87786'],
  ['#16193e', '#493468', '#b45f87']
]
const sky = computed(() => twilight[props.chapter])
const uid = 'cin-' + useId()
const paint = (name: string) => 'url(#' + uid + '-' + name + ')'
const roofline = Array.from({ length: 43 }, (_, i) => ({
  x: i * 33,
  y: 138 + ((i * 67 + i * i * 23) % 47)
}))
const people = ['#231932', '#452944', '#633657', '#2a203e']
</script>

<template>
  <svg
    :class="['cin-night', { 'cin-lit': passed, 'cin-premiere': finale }]"
    viewBox="0 0 1360 312"
    preserveAspectRatio="xMidYMid slice"
    role="img"
    :aria-label="
      finale
        ? '重映之夜，一只红风筝飞越了银幕'
        : '旧球场的露天影院，' + (passed ? '放映成功' : '放映机正在预览胶片')
    "
  >
    <defs>
      <linearGradient :id="uid + '-sky'" x2="0" y2="1">
        <stop :stop-color="sky[0]" />
        <stop offset=".38" :stop-color="sky[1]" />
        <stop offset=".64" :stop-color="sky[2]" />
      </linearGradient>
      <linearGradient :id="uid + '-light'">
        <stop stop-color="#fff5b3" stop-opacity=".82" />
        <stop offset="1" stop-color="#ffeaaa" stop-opacity=".08" />
      </linearGradient>
      <linearGradient :id="uid + '-field'" x2="0" y2="1">
        <stop stop-color="#80415a" />
        <stop offset="1" stop-color="#281d3c" />
      </linearGradient>
      <radialGradient :id="uid + '-paper'" r=".73">
        <stop stop-color="#fffbdb" />
        <stop offset=".73" stop-color="#ffe1a6" />
        <stop offset="1" stop-color="#c78268" />
      </radialGradient>
      <radialGradient :id="uid + '-glow'">
        <stop stop-color="#ffe791" stop-opacity=".89" />
        <stop offset="1" stop-color="#fd9971" stop-opacity="0" />
      </radialGradient>
      <pattern :id="uid + '-window'" width="13" height="14" patternUnits="userSpaceOnUse">
        <rect x="3" y="3" width="4" height="6" rx=".7" fill="#ffdb92" />
      </pattern>
      <pattern :id="uid + '-cloth'" width="5" height="4" patternUnits="userSpaceOnUse">
        <path d="M0 0H5" stroke="#642343" opacity=".17" />
      </pattern>
      <g :id="uid + '-bulb'">
        <path d="M-2 0h4v7h-4z" fill="#44293f" />
        <circle cy="10" r="19" :fill="paint('glow')" />
        <ellipse cy="10" rx="3.8" ry="5.3" fill="#fff3ac" />
      </g>
      <g :id="uid + '-reel'">
        <circle r="40" fill="#211832" stroke="#bd735c" stroke-width="3" />
        <circle r="35" fill="#5b3954" stroke="#edb276" stroke-width="2" />
        <g class="cin-spin">
          <circle
            v-for="i in 6"
            :key="i"
            cy="-22"
            r="9"
            :transform="'rotate(' + 60 * i + ')'"
            fill="#211832"
            stroke="#8f5855"
            stroke-width="2"
          />
        </g>
        <circle r="7" fill="#dda166" />
        <circle r="4" fill="#28182d" />
      </g>
      <g :id="uid + '-chair'">
        <path
          d="M5 22 1 58M42 22 48 58M-3 29 3 35M50 28 45 35"
          fill="none"
          stroke="#20182f"
          stroke-width="4"
        />
        <rect
          y="23"
          width="48"
          height="25"
          rx="4"
          fill="#432441"
          stroke="#2c1b35"
          stroke-width="3"
        />
        <path d="M3 27H45" stroke="#bd6a62" stroke-width="2" />
        <path d="M10 33H36M10 38H36" stroke="#703855" stroke-width="2" />
      </g>
      <g :id="uid + '-tree'">
        <path
          d="M0 4Q-70 90-38 104Q-85 131-33 152Q-45 185-1 174Q68 185 43 134Q58 107 28 78Q39 54 0 4Z"
          fill="#292041"
        />
        <path
          d="M0 64 1 190M0 132 29 107M0 111-19 86M0 152-22 126"
          stroke="#171633"
          stroke-width="5"
        />
      </g>
    </defs>

    <rect width="1360" height="312" :fill="paint('sky')" />
    <g class="cin-stars" fill="#ffe7c3">
      <circle
        v-for="i in 78"
        :key="i"
        :cx="(i * i * 33 + i * 541) % 1360"
        :cy="(i * 79) % 143"
        :r="0.65 + (i % 4) * 0.32"
      />
      <path
        v-for="x in [156, 435, 622, 906, 1199]"
        :key="x"
        :transform="'translate(' + x + ' ' + ((x % 83) + 8) + ')'"
        d="M-6 0-1-1 0-8 1-1 6 0 1 1 0 8-1 1Z"
      />
    </g>
    <g :transform="'translate(' + (357 + chapter * 12) + ' ' + (89 - chapter * 11) + ')'">
      <circle r="95" :fill="paint('glow')" opacity=".56" />
      <path d="M-2-19A21 21 0 1 0 19 7A18 18 0 0 1-2-19" fill="#ffefb8" />
    </g>
    <g fill="#ffc58e" opacity=".24">
      <path d="M0 99Q163 98 225 77T388 97L199 99 84 105H0ZM1032 107Q1158 91 1242 96T1360 86V97Z" />
      <path
        d="M216 115Q269 93 312 107L442 109 348 116ZM870 99Q1015 63 1090 82L1170 77Q1090 97 937 98Z"
      />
    </g>
    <path
      d="M0 128 70 144 144 131 213 112 259 142 309 129 424 164 523 111 773 170 928 136 957 115 989 128 1051 113 1166 159 1243 129 1360 119V211H0Z"
      fill="#6e416c"
      opacity=".7"
    />
    <g fill="#4a305b">
      <g v-for="(r, i) in roofline" :key="r.x" :transform="'translate(' + r.x + ' ' + r.y + ')'">
        <rect width="35" height="74" />
        <path v-if="i % 3 === 0" d="M4 2V-6H13V-2H15V-22H16V-3H30V2Z" />
        <rect width="32" height="47" :fill="paint('window')" :opacity="i % 3 === 1 ? 0.84 : 0.32" />
      </g>
    </g>
    <g
      v-for="side in [1, -1]"
      :key="side"
      :transform="side === 1 ? '' : 'translate(1360) scale(-1 1)'"
    >
      <use
        v-for="(x, i) in [5, 93, 130, 186, 232, 300, 421]"
        :key="x"
        :href="'#' + uid + '-tree'"
        :transform="'translate(' + x + ' 212) scale(' + (1.25 - i * 0.12) + ') translate(0 -190)'"
      />
      <path
        d="M0 201Q84 171 150 198Q226 156 284 194Q305 176 346 196Q409 165 456 196H605V242H0Z"
        fill="#241b3b"
      />
      <path d="M0 3 Q136 118 302 8 Q391 118 509 49" fill="none" stroke="#332541" stroke-width="3" />
      <use
        v-for="(pos, i) in [
          [28, 25],
          [67, 44],
          [109, 58],
          [155, 60],
          [202, 54],
          [238, 42],
          [277, 23],
          [326, 32],
          [354, 54],
          [389, 68],
          [425, 74],
          [460, 70],
          [493, 58]
        ]"
        :key="i"
        :href="'#' + uid + '-bulb'"
        :x="pos[0]"
        :y="pos[1]"
      />
      <path d="M301 3V218" stroke="#31233d" stroke-width="6" />
    </g>
    <path :fill="paint('field')" d="M0 209H1360V312H0Z" />
    <ellipse cx="680" cy="236" rx="362" ry="55" fill="#e07e68" opacity=".25" />
    <path
      d="M0 285 494 220H864L1360 285M524 223 389 312M835 223 970 312"
      fill="none"
      stroke="#f8b486"
      opacity=".5"
      stroke-width="2"
    />

    <!-- The portable screen, scaffold and weighted feet. -->
    <g stroke-linejoin="round">
      <path
        d="M464 234 504 33 549 234M469 211 503 225 544 211M812 234 856 33 896 234M817 211 857 225 892 211"
        stroke="#312039"
        fill="none"
        stroke-width="6"
      />
      <path d="M486 34V233H477M874 34V233H883" stroke="#c17864" fill="none" stroke-width="5" />
      <rect
        x="492"
        y="28"
        width="376"
        height="198"
        rx="4"
        fill="#40253e"
        stroke="#21182b"
        stroke-width="5"
      />
      <rect
        x="497"
        y="33"
        width="366"
        height="188"
        rx="1"
        :fill="paint('paper')"
        stroke="#c28b6d"
        stroke-width="2"
      />
      <path
        v-for="x in [503, 525, 548, 765, 815, 851]"
        :key="x"
        :d="'M' + x + ' 36v181'"
        stroke="#fff8d6"
        opacity=".4"
      />
      <svg x="507" y="35" width="346" height="184" overflow="hidden">
        <CinemaFrame
          :key="String(chapter) + '-' + shot + '-' + finale"
          :chapter="finale ? 3 : chapter"
          :shot="finale ? 2 : shot"
          active
          class="cin-projected"
        />
      </svg>
      <rect x="497" y="33" width="366" height="188" :fill="paint('cloth')" />
      <path d="M480 26h400M480 227h400" stroke="#211327" stroke-width="6" stroke-linecap="round" />
      <path d="M484 24h392M484 225h392" stroke="#d49363" stroke-width="2" />
      <g
        v-for="side in [0, 1]"
        :key="side"
        :transform="'translate(' + (454 + side * 420) + ' 186)'"
      >
        <rect width="32" height="48" rx="3" fill="#21172c" stroke="#874b53" stroke-width="2" />
        <circle cx="16" cy="30" r="11" fill="#3c2945" stroke="#ab695d" />
        <circle cx="16" cy="30" r="4" fill="#21172c" />
        <circle cx="16" cy="10" r="5" fill="#3c2945" stroke="#ab695d" />
      </g>
    </g>

    <!-- A lit refreshment kiosk. -->
    <g transform="translate(975 127)">
      <rect x="10" y="13" width="124" height="91" rx="3" fill="#341d38" />
      <rect x="19" y="24" width="105" height="42" fill="#f4a268" />
      <circle cx="47" cy="41" r="9" fill="#46263c" />
      <path
        d="M31 65Q30 46 46 46T63 65ZM74 65 71 47 86 47 83 65ZM92 65V51H104V65Z"
        fill="#46263c"
      />
      <rect x="12" y="67" width="121" height="6" fill="#9e4d5b" />
      <path d="M0 28 17 0H128L144 28Z" fill="#a3344c" />
      <path
        v-for="i in 4"
        :key="i"
        :d="'M' + (i * 28 - 8) + ' 0h13l' + (i * 9 - 23) + ' 28H' + (i * 36 - 34) + 'Z'"
        fill="#ffc888"
      />
      <path d="M59 82H85M51 88H93M59 94H85" stroke="#d8876a" stroke-width="2" />
    </g>
    <g
      v-for="(row, r) in [18, 16]"
      :key="row"
      :transform="r === 0 ? 'translate(159 223) scale(1.04)' : 'translate(95 261) scale(1.31)'"
    >
      <g
        v-for="n in row"
        :key="n"
        :transform="
          'translate(' + ((n - 1) * 54 + (n > row / 2 ? 36 : 0)) + ' ' + (n % 2) * 3 + ')'
        "
      >
        <g v-if="(n * 7 + r * 3) % 10 < 3 + chapter || finale" :fill="people[(n + r) % 4]">
          <circle cx="24" cy="10" :r="n % 3 === 1 ? 10 : 12" stroke="#e39676" stroke-width=".9" />
          <path d="M6 34Q5 17 24 16T43 34Z" />
          <circle v-if="n % 3 === 1" cx="19" cy="3" r="6" />
        </g>
        <use :href="'#' + uid + '-chair'" />
      </g>
    </g>

    <!-- A hand-cranked twin-reel projector, nearest the viewer. -->
    <g transform="translate(338 224)">
      <path class="cin-beam" d="M64-9 164-189 164-4 64 9Z" :fill="paint('light')" />
      <path
        d="M-52 5-40-54H41L31 0M-45 15-99 120M-6 10V113M24 4 68 116"
        fill="none"
        stroke="#1c172c"
        stroke-width="13"
      />
      <use :href="'#' + uid + '-reel'" x="-50" y="-68" />
      <use :href="'#' + uid + '-reel'" x="34" y="-68" />
      <rect
        x="-85"
        y="-35"
        width="131"
        height="80"
        rx="10"
        fill="#21172e"
        stroke="#bd735c"
        stroke-width="3"
      />
      <rect
        x="-77"
        y="-27"
        width="112"
        height="63"
        rx="5"
        fill="#352542"
        stroke="#774457"
        stroke-width="2"
      />
      <path
        d="M-64-13h34M-64-5h34M-64 3h34M-64 11h34M-64 19h34"
        stroke="#161225"
        stroke-width="4"
      />
      <circle cx="5" cy="5" r="18" fill="#21172e" stroke="#db9363" stroke-width="2" />
      <circle cx="5" cy="5" r="9" fill="#744356" />
      <path d="M33-13H50L71-23V21L50 12H33Z" fill="#251a31" stroke="#da9465" stroke-width="2" />
      <ellipse cx="71" cy="-1" rx="4" ry="20" fill="#ffeca7" />
      <circle cx="72" cy="-2" r="35" :fill="paint('glow')" />
    </g>

    <g v-if="passed || finale" class="cin-sparks" fill="#ffdd8a">
      <path
        v-for="i in 24"
        :key="i"
        :transform="
          'translate(' +
          (405 + ((i * 107) % 560)) +
          ' ' +
          (((i * 63) % 204) + 12) +
          ') scale(' +
          (0.46 + (i % 4) * 0.2) +
          ')'
        "
        d="M0-7 2-2 6 0 2 1 0 7-2 1-6 0-2-2Z"
      />
    </g>
    <g v-if="finale">
      <g transform="translate(672 238)">
        <path d="M-12 45Q-13 16 12 18T41 45" fill="#956275" />
        <circle cx="12" cy="9" r="17" fill="#ffe5c2" />
        <circle cx="-1" cy="7" r="10" fill="#e4c4af" />
        <circle cx="64" cy="21" r="12" fill="#251830" />
        <path d="M48 50Q49 28 63 27T79 50" fill="#ce594c" />
        <path d="M25 27 38 35 52 32" fill="none" stroke="#ffc195" stroke-width="5" />
        <path d="M35 26H45V36H35Z" fill="#f5be63" />
      </g>
      <g class="cin-flight">
        <path d="M711 260C697 186 823 163 852 55" fill="none" stroke="#d74144" stroke-width="1.9" />
        <path d="M841 76Q801 76 791 115T754 129" fill="none" stroke="#d6403e" stroke-width="4" />
        <path d="M799 96 804 107 816 109 809 114 791 104Z" fill="#ff6952" />
        <path d="M808 24 871 4 900 52 839 81Z" fill="#e62f35" stroke="#ffb85c" stroke-width="2" />
        <path d="M809 24 852 36 871 5 899 52 852 36 839 81Z" fill="#ff6e46" />
        <path d="M808 24 900 52M871 4 839 81" stroke="#ffe483" stroke-width="2" />
      </g>
    </g>
  </svg>
</template>

<style scoped>
.cin-night {
  width: 100%;
  height: 100%;
  display: block;
  background: #473157;
}
.cin-projected {
  animation: cin-open 0.35s ease both;
}
.cin-spin {
  animation: cin-rotate 6s linear infinite;
}
.cin-stars {
  animation: cin-shine 3.9s ease-in-out alternate infinite;
}
.cin-beam {
  animation: cin-beam 3s ease-in-out alternate infinite;
}
.cin-flight {
  animation: cin-launch 2s ease-out both;
}
.cin-sparks {
  animation: cin-shine 1.45s ease-in-out alternate infinite;
}
.cin-lit .cin-spin {
  animation-duration: 3s;
}
.cin-lit .cin-projected {
  filter: drop-shadow(1px 1px 1px #bb6d4b);
}
@keyframes cin-rotate {
  to {
    transform: rotate(1turn);
  }
}
@keyframes cin-beam {
  from {
    opacity: 0.46;
  }
  to {
    opacity: 0.72;
  }
}
@keyframes cin-shine {
  from {
    opacity: 0.24;
  }
  to {
    opacity: 0.95;
  }
}
@keyframes cin-open {
  from {
    opacity: 0.4;
  }
  to {
    opacity: 1;
  }
}
@keyframes cin-launch {
  from {
    transform: translate(-119px, 178px) scale(0.96);
    opacity: 0.1;
  }
  to {
    transform: translate(0);
    opacity: 1;
  }
}
@media (prefers-reduced-motion: reduce) {
  .cin-night * {
    animation: none !important;
  }
}
</style>
