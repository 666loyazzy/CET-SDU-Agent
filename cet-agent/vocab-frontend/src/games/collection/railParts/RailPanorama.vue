<script setup lang="ts">
import { computed, useId } from 'vue'
import type { StageProps } from '../stageKit'
import RailToken from './RailToken.vue'

const props = defineProps<Pick<StageProps, 'book' | 'index' | 'selected' | 'passed' | 'ending'>>()
const uid = 'rail-' + useId() + '-'
const paint = (name: string) => 'url(#' + uid + name + ')'
const skies = [
  ['#121942', '#304b80', '#e7a29d'],
  ['#0e1c44', '#224e77', '#79c1cd'],
  ['#142048', '#344977', '#b2a4bd'],
  ['#142347', '#345178', '#baafbc'],
  ['#343269', '#a87594', '#fbba89'],
  ['#605281', '#e79b92', '#ffe2a1'],
  ['#584677', '#d17a8a', '#ffd092']
]
const sky = computed(() => skies[props.index]!)
const first = computed(() => props.selected[0])
const gate = computed(() => props.selected.find((i) => i >= 3))
const time = computed(() => props.selected.find((i) => i < 3))
const addresses = [
  [-76, 153],
  [20, 88],
  [73, 152]
] as const
const lampColors = ['#fffde9', '#74ffaf', '#6dd9ff', '#ff7063']
const scenicTitles = [
  '邮车停靠在积雪的出发站',
  '邮列在高架桥上编组',
  '雪松站台上的邮袋',
  '台灯下的邮戳档案',
  '邮车驶向湖站门口',
  '晨光中的湖区邮路',
  '邮列窗灯与湖岸的回信'
]
</script>

<template>
  <svg
    class="rail-panorama"
    :class="{ 'rail-arrived': passed }"
    viewBox="-560 0 1120 200"
    preserveAspectRatio="xMidYMid slice"
    role="img"
    :aria-label="ending ? '老照片上的银雪花胸针' : scenicTitles[index]"
  >
    <defs>
      <linearGradient :id="uid + 'sky'" x2="0" y2="1">
        <stop :stop-color="sky[0]" />
        <stop offset=".59" :stop-color="sky[1]" />
        <stop offset="1" :stop-color="sky[2]" />
      </linearGradient>
      <linearGradient :id="uid + 'water'" x2="0" y2="1">
        <stop stop-color="#e1c3b4" />
        <stop offset=".18" stop-color="#9e9cbc" />
        <stop offset="1" stop-color="#3b5675" />
      </linearGradient>
      <linearGradient :id="uid + 'snow'" x2="0" y2="1">
        <stop stop-color="#f8f2ff" />
        <stop offset=".45" stop-color="#c9ddf2" />
        <stop offset="1" stop-color="#82a3c7" />
      </linearGradient>
      <linearGradient :id="uid + 'red'" x2="0" y2="1">
        <stop stop-color="#994348" />
        <stop offset=".6" stop-color="#752535" />
        <stop offset="1" stop-color="#481f37" />
      </linearGradient>
      <radialGradient :id="uid + 'glow'">
        <stop stop-color="#fffccd" stop-opacity=".97" />
        <stop offset=".26" stop-color="#ffd57b" stop-opacity=".52" />
        <stop offset="1" stop-color="#ffae63" stop-opacity="0" />
      </radialGradient>
      <radialGradient :id="uid + 'halo'">
        <stop stop-color="#fffcdf" stop-opacity=".75" />
        <stop offset=".4" stop-color="#ffe9c8" stop-opacity=".24" />
        <stop offset="1" stop-color="#fff0d0" stop-opacity="0" />
      </radialGradient>
      <linearGradient :id="uid + 'beam'">
        <stop stop-color="#ffdb90" stop-opacity="0" />
        <stop offset="1" stop-color="#ffdc95" stop-opacity=".72" />
      </linearGradient>
      <pattern :id="uid + 'ties'" width="13" height="11" patternUnits="userSpaceOnUse">
        <path d="M2 0h8v11H2z" fill="#844c41" />
      </pattern>
      <pattern :id="uid + 'bricks'" width="26" height="12" patternUnits="userSpaceOnUse">
        <path d="M0 0h26m0 6H0m5 0V0m13 6v6" stroke="#fff2c5" stroke-width=".65" opacity=".23" />
      </pattern>
      <g :id="uid + 'pine'">
        <path d="M-3 0v-22h6V0" fill="#463747" />
        <path
          d="m0-78-15 36 6-2-13 22 9-2-14 17 21-3 7 3 26-3-13-14 8 1-14-23 7 4z"
          fill="#163454"
        />
        <path
          d="m0-78-3 19-8 12 12-5-9 20-8 6 16-6-4 14-14 8 20-3 20 2-15-11v-11l8 5-8-13-4-13 6 4z"
          fill="#376884"
        />
        <path
          d="m0-81-14 32 10-6 4 3 4-6 8 7zm-8 42-12 14 14-4 5-8 7 4 13 5-7-12 2 5-10-6-8 4zm-6 16L-28-9l18-5 7-6 7 3 4-3 12 6-7-9-6-2-8 4-4-4z"
          fill="#c1d9eb"
        />
        <path d="M-10-25 0-36l9 5-6-7-4 1zM0-81l-7 22 7-5 5 4z" fill="#f9f7fc" />
      </g>
      <g :id="uid + 'lamp'">
        <path d="M-6 0h12L3-11 2-78h-4l-1 67z" fill="#152b45" />
        <path d="M-5-7H5M-3-59h6" stroke="#d99b4f" stroke-width="2" />
        <path d="M-9-88h18l-4 19H-5z" fill="#ffe89b" stroke="#182940" stroke-width="3" />
        <path d="m-12-87 12-13 12 13z" fill="#1f324e" />
        <path d="m-12-88 12-12 10 9-9-3z" fill="#ecf5fa" />
        <circle cy="-78" r="37" :fill="paint('glow')" class="rail-warm" />
      </g>
      <g :id="uid + 'flake'" stroke="#f7ffff" stroke-width="1.6" stroke-linecap="round">
        <path
          v-for="i in 6"
          :key="i"
          :transform="'rotate(' + i * 60 + ')'"
          d="M0 0v-10m-3 2 3 3 3-3"
          fill="none"
        />
        <circle r="2" fill="#aac9ed" />
      </g>
      <g :id="uid + 'station'">
        <path d="M-128 0v-66h256V0z" fill="#a54b42" />
        <path d="M-128 0v-66h256V0z" :fill="paint('bricks')" />
        <path d="M-140-58l18-25h244l18 25z" fill="#243554" />
        <path d="M-139-64l16-21h245l17 20-46-2-20 2-31-3-38 3-35-2-51 4z" :fill="paint('snow')" />
        <path d="M-130-58h260M-128-12h256" stroke="#773040" stroke-width="5" />
        <g
          v-for="j in [-5, -4, -3, -2, 2, 3, 4, 5]"
          :key="j"
          :transform="'translate(' + j * 22 + ',0)'"
        >
          <path
            d="M-7-20v-23a7 7 0 0 1 14 0v23z"
            fill="#ffbf63"
            stroke="#522d3b"
            stroke-width="3"
          />
          <path d="M0-50v30m-7-18H7" stroke="#9c493e" stroke-width="1.5" />
          <path d="M-8-19H8" stroke="#ffe7ca" stroke-width="2" />
          <ellipse cy="-32" rx="20" ry="32" :fill="paint('glow')" opacity=".55" />
        </g>
        <path d="M-32 0v-95l32-23 32 23V0z" fill="#944143" stroke="#553345" stroke-width="3" />
        <path d="M-32 0v-95l32-23 32 23V0z" :fill="paint('bricks')" />
        <path d="M-39-88 0-121l39 33" stroke="#273653" stroke-width="8" fill="none" />
        <path d="M-40-91 0-126l40 35-10-2-30-25-31 25z" fill="#f3f9ff" />
        <circle cy="-83" r="15" fill="#ffeabc" stroke="#382d40" stroke-width="4" />
        <path d="M0-94v11l-8 3" stroke="#4d3741" stroke-width="2.5" fill="none" />
        <path d="M-19 0v-34q0-19 19-19t19 19V0" fill="#25354c" stroke="#e0a670" stroke-width="3" />
        <path d="M-13-8v-24q0-14 13-14t13 14v24z" fill="#ffc878" />
        <path d="M0-46V0m-15-32h30" stroke="#3f3443" stroke-width="3" />
        <path d="M-39-56h78l-6-9h-66z" fill="#25304c" />
        <path d="M-39-60h78l-7-6h-64z" fill="#e8f3ff" />
      </g>
    </defs>

    <!-- The snow line spans wide screens. All route actions stay inside the central 320 units. -->
    <rect x="-560" width="1120" height="200" :fill="paint('sky')" />
    <g v-if="index < 5">
      <circle
        v-for="n in 99"
        :key="n"
        :cx="((n * 317) % 1120) - 560"
        :cy="(n * n * 47) % 93"
        :r="n % 8 === 0 ? 1.1 : 0.55"
        fill="#fff8e5"
        :opacity="0.35 + (n % 6) * 0.1"
      />
      <path
        v-for="x in [-232, -80, 42, 158, 318]"
        :key="x"
        :transform="'translate(' + x + ',' + (35 + (x % 17)) + ')'"
        d="M0-4 1-1 4 0 1 1 0 4-1 1-4 0-1-1z"
        fill="#fff6d2"
      />
    </g>
    <g :transform="'translate(' + (index === 2 ? 87 : -100) + ',' + (index < 4 ? 36 : 56) + ')'">
      <circle r="65" :fill="paint('halo')" />
      <circle :r="index < 4 ? 13 : 21" fill="#fff1c4" />
      <path
        v-if="index < 4"
        d="M-4-9a3 3 0 1 0 0 6 3 3 0 0 0 0-6M5 1a2 2 0 1 0 0 4"
        fill="#ead9bc"
      />
    </g>
    <g :transform="'translate(0,' + (index > 3 ? -16 : 0) + ')'">
      <g :transform="'translate(' + ((index % 3) - 1) * 65 + ',0)'">
        <g v-for="i in [-2, -1, 0, 1, 2]" :key="i" :transform="'translate(' + i * 295 + ',0)'">
          <path d="M-155 128-92 61l36 23 52-46 48 45 39-30 72 74v22h-310" fill="#5c76a1" />
          <path
            d="M-155 128-92 61l-12 27 12-6-14 24zm104-33 47-57-10 39 5-3-13 29zm73 24 61-66-5 34 15 32z"
            fill="#8ca2c2"
          />
          <path
            d="M-119 89-92 61l27 19-18-6-4 6-6-7-13 13 4-8zm76-16 39-35 31 29-24-12-5 13-4-11-26 20 4-11zm100 0 26-20 25 26-22-12 2 9-11-8-16 10z"
            fill="#e0e4f1"
          />
          <path d="M-155 131-69 81l56 23 33-24 31 11 38-10 68 43v20h-312z" fill="#465d85" />
        </g>
      </g>
      <path
        v-if="index >= 4"
        d="M-560 75q320 17 580 1t540 3v58H-560"
        :fill="sky[2]"
        opacity=".27"
      />
      <g opacity=".76">
        <use
          v-for="n in 113"
          :key="n"
          :href="'#' + uid + 'pine'"
          :transform="
            'translate(' + (n * 10 - 571) + ',123) scale(' + (0.24 + ((n * 3) % 7) * 0.049) + ')'
          "
        />
      </g>
      <path
        d="M-560 112q65-8 184 1t188-7 180 4 147-1 141-5 260 1v100H-560z"
        :fill="paint('snow')"
      />
    </g>
    <g v-if="index >= 5">
      <path d="M-560 93q231-7 392 0t236-2 492 5v108H-560z" :fill="paint('water')" />
      <g stroke-linecap="round">
        <path
          v-for="n in 61"
          :key="n"
          :d="
            'M' +
            (((n * 143) % 1120) - 560) +
            ' ' +
            (97 + ((n * 23) % 85)) +
            'h' +
            (5 + (n % 12) * 3)
          "
          stroke="#e2e1ed"
          opacity=".63"
          :stroke-width="0.6 + (n % 3) * 0.4"
        />
        <path
          v-for="n in 11"
          :key="n"
          :d="'M' + (-95 - (n % 4) * 8) + ' ' + (99 + n * 4) + 'h' + (6 + (n % 5) * 7)"
          stroke="#ffdca5"
          opacity=".8"
          stroke-width="2"
        />
      </g>
      <path
        d="M-560 168q115-8 234-13t201-9 115 5 171-14 208 22 191-2v49H-560z"
        :fill="paint('snow')"
      />
    </g>
    <g v-else>
      <path d="M-560 137q176-18 276-9t177-5q146 19 279 3t388 5v72H-560z" :fill="paint('snow')" />
      <path d="M-560 144q123-14 280-7t255-4q188 6 337 3t248 11v13H-560z" fill="#9ab6d3" />
    </g>
    <g v-for="n in [-1, 1]" :key="n">
      <use
        v-for="i in 17"
        :key="i"
        :href="'#' + uid + 'pine'"
        :transform="
          'translate(' +
          n * (108 + i * 26) +
          ',' +
          (index >= 5 ? 94 : 139) +
          ') scale(' +
          (0.35 + ((i * 5 + n * 3 + index) % 8) * 0.115) +
          ')'
        "
      />
    </g>
    <g v-if="index === 0 || index === 2 || index === 4">
      <use
        :href="'#' + uid + 'station'"
        :transform="
          index === 0
            ? 'translate(83,140) scale(.92)'
            : index === 2
              ? 'translate(-77,145) scale(.8)'
              : 'translate(0,130) scale(.79)'
        "
      />
      <path d="M-560 147Q-215 138 0 146t560-4v64H-560" :fill="paint('snow')" />
      <g v-if="index !== 4" stroke="#34455f" stroke-width="3">
        <path d="M-560 149H560v7H-560z" :fill="paint('ties')" />
        <path d="M-560 161H560" stroke="#fff" />
      </g>
    </g>
    <g v-if="index === 1">
      <rect x="-560" width="1120" y="127" height="80" fill="#385475" />
      <path d="M-560 153q157-17 289 3t273 19 205-18 353 12v33H-560" fill="#6985a5" />
      <path d="M-560 166q127-26 238 2t248 26 248-14 386-24v50H-560" fill="#456483" />
      <rect x="-560" width="1120" y="139" height="9" fill="#26364e" />
      <g v-for="i in 11" :key="i" :transform="'translate(' + (i - 6) * 108 + ',145)'">
        <path
          d="M-55 70V0H55v70H44V53Q44 9 0 9t-44 44v17z"
          fill="#73464f"
          stroke="#372f46"
          stroke-width="4"
        />
        <path d="M-55 70V0H55v70H44V53Q44 9 0 9t-44 44v17z" :fill="paint('bricks')" />
        <path d="M-37 66V53Q-37 16 0 16t37 37v13" stroke="#d99872" stroke-width="3" fill="none" />
      </g>
      <path d="M-560 135H560v7H-560" :fill="paint('ties')" stroke="#1b314a" stroke-width="3" />
      <path d="M-560 144H560" stroke="#dde6fa" stroke-width="3" />
    </g>

    <g
      v-if="index === 0 || index === 1"
      :transform="index === 0 ? 'translate(-106,149) scale(.93)' : 'translate(-139,136) scale(.61)'"
    >
      <g :class="{ 'rail-leaving': passed && index === 1 }">
        <path d="M9-36-163-72v99L9-31z" :fill="paint('beam')" />
        <RailToken shape="engine" x="0" y="-84" width="120" height="90" />
        <circle cx="7" cy="-35" r="41" :fill="paint('glow')" />
        <g fill="#eef5ff" opacity=".7">
          <circle
            v-for="n in 4"
            :key="n"
            class="rail-steam"
            :style="{ 'animation-delay': -n * 1.1 + 's' }"
            cx="25"
            cy="-77"
            :r="4 + n"
          />
        </g>
        <g v-if="index === 0">
          <RailToken
            v-for="n in 6"
            :key="n"
            shape="car"
            :id="n % 3"
            :x="n * 120"
            y="-84"
            width="120"
            height="90"
          />
        </g>
        <g v-else>
          <g v-for="n in 3" :key="n" :transform="'translate(' + n * 120 + ',-84)'">
            <RailToken
              v-if="selected[n - 1] !== undefined"
              :id="selected[n - 1]"
              shape="car"
              width="120"
              height="90"
              class="rail-pop"
            />
            <rect
              v-else
              x="6"
              y="21"
              width="108"
              height="54"
              rx="8"
              stroke="#fff3d8"
              fill="#152d51"
              fill-opacity=".4"
              stroke-width="2"
              stroke-dasharray="5 6"
            />
          </g>
        </g>
      </g>
    </g>

    <g v-if="index === 0">
      <use :href="'#' + uid + 'lamp'" transform="translate(-130 175) scale(1.13)" />
      <path d="M158 167V39H106" stroke="#1a3348" stroke-width="6" fill="none" />
      <path d="M158 55 128 39" stroke="#d79e50" stroke-width="3" />
      <RailToken
        v-if="first !== undefined"
        :id="first"
        shape="sign"
        x="101"
        y="39"
        width="50"
        height="38"
        lit
      />
      <g v-else transform="translate(106 45) scale(.36)">
        <rect width="112" height="66" rx="8" fill="#1a3e56" stroke="#ffc96a" stroke-width="4" />
        <path d="M24 32H86m-14-14 14 14-14 14" stroke-width="7" stroke="#ffecc8" fill="none" />
      </g>
      <g transform="translate(46 99)">
        <ellipse cy="75" rx="24" ry="4" fill="#384967" opacity=".4" />
        <path
          d="M-7 61v11h-6m20-11v11h-3"
          stroke="#312d40"
          stroke-width="7"
          fill="none"
          stroke-linecap="round"
        />
        <path
          d="M-11 19q-7 12-9 43 19 6 39 0-1-32-10-43z"
          fill="#284058"
          stroke="#1e293c"
          stroke-width="2"
        />
        <circle cx="12" cy="-1" r="9" fill="#bcc0ce" />
        <ellipse rx="16" ry="17" fill="#e4dfe0" />
        <ellipse cx="-3" cy="4" rx="13" ry="14" fill="#f4bf8a" />
        <path d="M-17 3q0-21 18-18 12 4 13 20Q2 4-5-7q-4 8-12 10" fill="#f7edf1" />
        <path
          d="M-12 5v2M-3 5v2m-7 5 4 1"
          stroke="#43364a"
          stroke-width="2"
          stroke-linecap="round"
        />
        <path
          d="M-14 17q13 8 28-1M8 20l6 23"
          stroke="#ce463f"
          stroke-width="8"
          stroke-linecap="round"
          fill="none"
        />
        <use :href="'#' + uid + 'flake'" transform="translate(-4 32) scale(.62)" />
        <g :transform="passed ? 'rotate(55 -14 26)' : ''">
          <path d="M-13 28-26 42" stroke="#24324c" stroke-width="10" stroke-linecap="round" />
          <circle cx="-27" cy="43" r="5" fill="#c64738" />
        </g>
      </g>
      <g
        class="rail-glide"
        :style="{
          transform: 'translateX(' + (first === undefined ? -69 : (first - 1) * 85) + 'px)'
        }"
      >
        <ellipse cy="183" rx="42" ry="5" fill="#4f6085" opacity=".5" />
        <RailToken shape="cart" x="-44" y="122" width="88" height="66" />
        <RailToken
          shape="mail"
          x="-11"
          y="128"
          width="36"
          height="27"
          transform="rotate(8 6 140)"
        />
      </g>
    </g>
    <g v-else-if="index === 1">
      <path d="M-151 77v61" stroke="#17243b" stroke-width="4" />
      <rect
        x="-161"
        y="58"
        width="20"
        height="35"
        rx="9"
        fill="#18293d"
        stroke="#efb961"
        stroke-width="1.5"
      />
      <circle cx="-151" cy="68" r="5" :fill="passed ? '#572f39' : '#ff675d'" />
      <circle cx="-151" cy="83" r="5" :fill="passed ? '#80ffc2' : '#265864'" />
      <circle v-if="passed" cx="-151" cy="83" r="13" fill="#6bffcc" opacity=".28" />
    </g>
    <g v-else-if="index === 2">
      <use :href="'#' + uid + 'pine'" transform="translate(85 147) scale(1.8)" />
      <use :href="'#' + uid + 'pine'" transform="translate(124 147) scale(1.1)" />
      <use :href="'#' + uid + 'lamp'" transform="translate(-117 164) scale(1.2)" />
      <ellipse cy="184" rx="112" ry="9" fill="#52658c" opacity=".45" />
      <g :class="{ 'rail-unload': passed }">
        <path
          d="M-99 127h18l15 35H93"
          fill="none"
          stroke="#243654"
          stroke-width="6"
          stroke-linecap="round"
        />
        <circle
          v-for="x in [-46, 64]"
          :key="x"
          :cx="x"
          cy="175"
          r="10"
          fill="#c9b68e"
          stroke="#23364e"
          stroke-width="6"
        />
        <path d="M-74 148H95v17H-74z" fill="#af623a" stroke="#713931" stroke-width="3" />
        <path d="M-72 154H93M-72 162H93" stroke="#e89b5c" stroke-width="2" />
        <g v-for="n in 2" :key="n" :transform="'translate(' + (-85 + (n - 1) * 80) + ',77)'">
          <RailToken
            v-if="selected[n - 1] !== undefined"
            shape="bag"
            :id="selected[n - 1]"
            width="106"
            height="80"
            class="rail-pop"
          />
          <path
            v-else
            d="M27 65Q22 33 44 23L40 9q10-3 24 0l-4 14q20 9 18 42z"
            fill="#1d365a"
            fill-opacity=".36"
            stroke="#fff7da"
            stroke-dasharray="3 3"
          />
        </g>
      </g>
      <g v-if="passed" transform="translate(94 128) rotate(9)">
        <RailToken shape="mail" x="-29" y="-22" width="58" height="43.5" class="rail-pop" />
      </g>
    </g>
    <g v-else-if="index === 4">
      <g v-for="g in [3, 4]" :key="g" :transform="'translate(' + (g === 3 ? -154 : 56) + ',85)'">
        <RailToken shape="meet" :id="g" width="98" height="73.5" :lit="gate === g" />
        <ellipse v-if="gate === g" cx="49" cy="73" rx="58" ry="34" :fill="paint('glow')" />
      </g>
      <g
        class="rail-glide"
        :style="{
          transform: 'translateX(' + (gate === undefined ? 0 : gate === 3 ? -84 : 84) + 'px)'
        }"
      >
        <ellipse cy="182" rx="54" ry="5" fill="#4f6085" opacity=".5" />
        <path d="M-45 153-127 154v26l82-18z" :fill="paint('beam')" />
        <RailToken shape="van" x="-48" y="118" width="96" height="72" />
        <circle cx="-42" cy="158" r="27" :fill="paint('glow')" />
      </g>
      <RailToken
        v-if="time !== undefined"
        :id="time"
        shape="meet"
        lit
        x="-39"
        y="35"
        width="78"
        height="58.5"
      />
      <g v-else transform="translate(0 64)">
        <circle r="14" fill="#1c435a" stroke="#e6b565" stroke-width="2" />
        <use :href="'#' + uid + 'flake'" />
      </g>
      <RailToken
        v-if="passed"
        shape="mail"
        x="-23"
        y="112"
        width="46"
        height="34.5"
        class="rail-pop"
      />
    </g>
    <g v-else-if="index === 5">
      <g
        v-for="(home, id) in addresses"
        :key="id"
        :transform="'translate(' + home[0] + ',' + home[1] + ')'"
      >
        <ellipse cy="-1" :rx="id === 1 ? 34 : 48" ry="5" fill="#d4dfeb" />
        <RailToken
          :id="id"
          shape="house"
          :x="id === 1 ? -33 : -46"
          :y="id === 1 ? -46 : -65"
          :width="id === 1 ? 66 : 92"
          :height="id === 1 ? 49.5 : 69"
          :lit="first === id"
        />
        <g v-if="first === id" :transform="'translate(0,' + (id === 1 ? -55 : -77) + ')'">
          <circle r="41" :fill="paint('glow')" />
          <RailToken
            shape="mail"
            x="-22"
            y="-17"
            width="44"
            height="33"
            :class="passed ? 'rail-deliver' : 'rail-float'"
          />
          <path v-if="!passed" d="M-5 17H5L0 22z" fill="#973843" />
          <path
            v-else
            d="m-7 -4 5 5 10-10"
            fill="none"
            stroke="#225343"
            stroke-width="4"
            stroke-linecap="round"
          />
        </g>
      </g>
      <g
        class="rail-glide"
        :style="{
          transform:
            'translateX(' + (first === undefined ? -125 : (addresses[first]?.[0] ?? 0)) + 'px)'
        }"
      >
        <RailToken shape="van" x="-34" y="138" width="68" height="51" />
      </g>
    </g>
    <g v-else-if="index === 6">
      <RailToken
        shape="house"
        :id="book === 'cet4' ? 1 : 0"
        x="-32"
        y="43"
        width="64"
        height="48"
        :lit="passed"
      />
      <g v-if="passed">
        <g v-for="(id, n) in selected" :key="n" :transform="'translate(' + (n - 1) * 13 + ',77)'">
          <circle
            r="15"
            :fill="lampColors[id]"
            class="rail-reply"
            :style="{ 'animation-delay': n * 0.54 + 's' }"
          />
          <circle r="3" :fill="lampColors[id]" />
        </g>
      </g>
      <g :class="{ 'rail-depart': passed }">
        <path
          d="M-165 148Q-165 111-130 111h260q35 0 35 37v54h-330z"
          :fill="paint('red')"
          stroke="#292940"
          stroke-width="4"
        />
        <path d="M-165 141Q-159 107-129 107h258q30 0 36 34z" fill="#203352" />
        <path
          d="M-159 126q2-18 34-21h249q29 3 36 20l-58-4-20 3-16-4-45 2-9 3-52-5-27 4-35-3z"
          :fill="paint('snow')"
        />
        <path d="M-162 141H162M-165 193H165" stroke="#ffb96f" stroke-width="3" />
        <g v-for="n in 3" :key="n" :transform="'translate(' + (n - 2) * 76 + ',168)'">
          <rect
            x="-31"
            y="-21"
            width="62"
            height="41"
            rx="6"
            fill="#1c2d4a"
            stroke="#b16c4e"
            stroke-width="2"
          />
          <g v-if="selected[n - 1] !== undefined">
            <rect
              x="-28"
              y="-18"
              width="56"
              height="35"
              rx="4"
              :fill="lampColors[selected[n - 1]!]"
              opacity=".84"
            />
            <circle
              r="36"
              :fill="lampColors[selected[n - 1]!]"
              :class="passed ? 'rail-reply' : 'rail-pulse'"
              :style="{ 'animation-delay': passed ? (n - 1) * 0.36 + 's' : '0s' }"
            />
            <use :href="'#' + uid + 'flake'" />
          </g>
          <path d="M-25 5-6-14h-13l-6 6z" fill="#fff" opacity=".26" />
        </g>
      </g>
    </g>
    <g v-if="index !== 3">
      <g v-for="n in [-1, 1]" :key="n">
        <use
          v-for="i in 7"
          :key="i"
          :href="'#' + uid + 'pine'"
          :transform="
            'translate(' +
            n * (134 + i * 57) +
            ',' +
            (176 + ((i * 29) % 51)) +
            ') scale(' +
            (1 + ((i * 19) % 7) * 0.19) +
            ')'
          "
        />
      </g>
      <g v-if="index !== 1 && index !== 6">
        <path
          d="M-560 171q89-13 200-4t154 5q57 9 110 18t153 4 154-15q86 6 192-8t157-1v39H-560"
          :fill="paint('snow')"
        />
        <path
          d="M-560 189q135-19 259 6t254 8m113 1q151-25 262-16t232 0"
          fill="none"
          stroke="#e6f4ff"
          stroke-width="5"
        />
      </g>
    </g>
    <g :opacity="index > 4 ? 0.38 : 0.82" fill="#fff">
      <g v-for="row in 2" :key="row" :class="row === 1 ? 'rail-flurry' : 'rail-drift'">
        <circle
          v-for="n in 84"
          :key="n"
          :cx="((n * 307 + row * 71) % 1200) - 592"
          :cy="((n * 73 + row * 17) % 266) - 66"
          :r="((n % 4) + 1) * 0.31"
          :opacity="0.5 + 0.14 * (n % 4)"
        />
      </g>
    </g>

    <g v-if="index === 3">
      <g v-for="x in [-410, -258, -106, 46, 198, 350, 502]" :key="x">
        <rect :x="x" width="12" height="150" fill="#372e40" />
        <rect :x="x" width="4" height="150" fill="#69403d" />
      </g>
      <path d="M-560 36H560M-560 123H560" stroke="#342e40" stroke-width="9" />
      <rect x="-560" y="126" width="1120" height="80" fill="#784337" />
      <path d="M-560 128H560M-560 151H560M-560 182H560" stroke="#b46843" stroke-width="2" />
      <path d="M-560 132H560M-560 155H560M-560 185H560" stroke="#4e3137" stroke-width="3" />
      <g v-for="side in [-1, 1]" :key="side" :transform="'translate(' + side * 235 + ',115)'">
        <path d="M-59 0h118v30H-59z" fill="#a8483b" stroke="#583440" stroke-width="4" />
        <path d="M-43-23h98V0h-98z" fill="#183f4b" stroke="#372d40" stroke-width="4" />
        <path d="M-43 0v30M38 0v30m-63-53v23m63-23V0" stroke="#efbb71" stroke-width="5" />
        <path d="M-26 15h49m-37-27h37" stroke="#d9ad67" stroke-width="4" />
      </g>
      <g transform="translate(-118 152)">
        <ellipse rx="29" ry="9" fill="#352638" />
        <path d="M-25 2q14-18 50 0z" fill="#ffa944" />
        <path d="M0 0v-73l39-38" stroke="#442f41" stroke-width="9" fill="none" />
        <path d="M0 0v-73l39-38" stroke="#efa855" stroke-width="4" fill="none" />
        <path d="m21-66 100 88 135-62L72-95z" fill="#ffdb8d" opacity=".19" />
        <ellipse cx="56" cy="-79" rx="88" ry="76" :fill="paint('glow')" />
        <path d="M18-66q-4-60 55-35z" fill="#34615c" stroke="#26434b" stroke-width="3" />
        <path d="m18-66 55-35" stroke="#ffdf85" stroke-width="5" stroke-linecap="round" />
      </g>
      <g transform="rotate(-6)">
        <rect x="-80" y="89" width="160" height="95" rx="3" fill="#392439" opacity=".47" />
        <rect x="-82" y="84" width="160" height="95" rx="3" fill="#f5da9e" />
        <rect
          x="-76"
          y="89"
          width="148"
          height="85"
          rx="3"
          fill="#fff1cf"
          stroke="#a4463a"
          stroke-width="2"
          stroke-dasharray="11 8"
        />
        <path d="M-61 140h70m-70 11h49m-49 10h26" stroke="#c99f72" stroke-width="2" />
        <text
          x="-64"
          y="132"
          font-size="22"
          fill="#554052"
          font-family="Georgia,serif"
          font-style="italic"
        >
          Robin
        </text>
        <g v-if="first !== undefined" :key="first" class="rail-pop">
          <RailToken shape="seal" :id="first" x="0" y="94" width="75" height="56.25" />
        </g>
        <circle
          v-else
          cx="38"
          cy="123"
          r="23"
          fill="none"
          stroke="#936443"
          stroke-width="2"
          stroke-dasharray="4 3"
        />
      </g>
      <path d="m74 139 39 37" stroke="#402639" stroke-width="15" stroke-linecap="round" />
      <path d="m74 135 39 37" stroke="#be6642" stroke-width="8" stroke-linecap="round" />
      <circle
        cx="50"
        cy="117"
        r="34"
        fill="#a7e4e5"
        fill-opacity=".15"
        stroke="#443341"
        stroke-width="7"
      />
      <circle cx="50" cy="117" r="35" fill="none" stroke="#ffcd6b" stroke-width="3" />
      <path
        d="M24 112q6-17 22-19"
        fill="none"
        stroke="#fff"
        opacity=".65"
        stroke-width="4"
        stroke-linecap="round"
      />
      <g v-if="passed" transform="translate(-34 152) rotate(-9)">
        <circle r="16" fill="#a43138" stroke="#f9be61" stroke-width="2" />
        <use :href="'#' + uid + 'flake'" />
      </g>
      <g transform="translate(118 112)" :class="{ 'rail-ink': passed }">
        <path
          d="M-8-4q9-15-3-31a14 14 0 1 1 22 0Q-1-19 8-4"
          fill="#963937"
          stroke="#422b3a"
          stroke-width="3"
        />
        <rect
          x="-22"
          y="-8"
          width="44"
          height="12"
          rx="4"
          fill="#d58348"
          stroke="#452b37"
          stroke-width="2"
        />
        <path d="M-22 6H22" stroke="#322836" stroke-width="5" />
      </g>
    </g>
    <g v-if="ending" transform="rotate(-6 0 100)">
      <g class="rail-photo">
        <rect x="-72" y="12" width="152" height="183" fill="#101f3b" opacity=".45" rx="3" />
        <rect x="-76" y="8" width="152" height="183" fill="#fff0cd" rx="2" />
        <rect x="-68" y="16" width="136" height="148" fill="#ca9c75" />
        <path d="M-68 87-21 40 6 64 28 47 68 87v76H-68z" fill="#977464" />
        <path d="M-68 117q28-16 68 0t68 0v46H-68" fill="#efd4a4" />
        <g transform="translate(-22 79)">
          <path d="M-40 85v-37q0-24 40-24t42 35v26" fill="#48363a" />
          <path d="M-18 26 1 66l19-40-19 5" fill="#856555" />
          <path d="m-10 28 10 21 13-21z" fill="#f6ddab" />
          <circle r="27" fill="#573c3b" />
          <ellipse rx="22" ry="24" cy="3" fill="#f1bf8b" />
          <path d="M-24-2q16-3 19-13Q4-4 24-2l-5-17h-38z" fill="#644539" />
          <path d="M-24-9q-29-17 7-27 40-5 46 8 4 10-5 15l-10 5q-26 7-38-1" fill="#4a373b" />
          <path d="M-23-17H23" stroke="#e4b168" stroke-width="3" />
          <circle cy="-26" r="4" fill="#ebc47d" />
          <path
            d="M-11 2v4m20-4v4M-6 13q6 6 12 0"
            stroke="#56393a"
            stroke-width="2.6"
            stroke-linecap="round"
            fill="none"
          />
          <use :href="'#' + uid + 'flake'" transform="translate(-21,49) scale(1.1)" />
          <circle cx="-21" cy="49" r="24" :fill="paint('halo')" class="rail-warm" />
        </g>
        <g transform="translate(28 113)">
          <path d="M-30 51q0-33 30-33t32 33" fill="#a35c40" />
          <ellipse rx="21" ry="22" fill="#f5c591" stroke="#70493c" stroke-width="3" />
          <path d="M-24-3q-3-28 24-28t24 28z" fill="#985f4c" />
          <circle cy="-31" r="7" fill="#ffecbf" />
          <path
            d="M-22-6H22M-20 21h37m-27 0v21"
            stroke="#ffe9b8"
            stroke-width="8"
            stroke-linecap="round"
          />
          <path
            d="M-12 4q3-5 6 0M6 4q3-5 6 0m-16 7q4 5 8 0"
            fill="none"
            stroke="#67403b"
            stroke-width="2.5"
            stroke-linecap="round"
          />
        </g>
        <text
          y="182"
          x="0"
          text-anchor="middle"
          font-family="Georgia,serif"
          font-size="14"
          font-style="italic"
          fill="#78573e"
        >
          Robin &amp; Mum
        </text>
      </g>
    </g>
  </svg>
</template>

<style scoped>
.rail-panorama {
  display: block;
  width: 100%;
  height: 100%;
  overflow: hidden;
  background: #283754;
}
.rail-glide {
  transition: transform 0.56s cubic-bezier(0.35, 0, 0.25, 1);
}
.rail-steam {
  animation: rail-vapour 4.4s linear infinite;
  transform-origin: 25px -77px;
}
.rail-warm {
  animation: rail-warmth 3s ease-in-out alternate infinite;
}
.rail-flurry {
  animation: rail-snow 8s linear infinite;
}
.rail-drift {
  animation: rail-snow 5s -2s linear infinite;
}
.rail-pop {
  animation: rail-drop 0.38s ease-out;
}
.rail-leaving {
  animation: rail-leave 2s ease-out both;
}
.rail-unload {
  animation: rail-lift 0.56s ease both;
}
.rail-float {
  animation: rail-bob 1.6s alternate ease-in-out infinite;
}
.rail-deliver {
  animation: rail-deliver-letter 0.65s ease-in both;
}
.rail-pulse {
  opacity: 0.18;
}
.rail-reply {
  opacity: 0.14;
  animation: rail-echo 2.7s ease-out infinite;
}
.rail-depart {
  animation: rail-start 0.9s ease both;
}
.rail-ink {
  animation: rail-stamp 0.62s ease-in-out;
}
.rail-photo {
  animation: rail-drop 0.68s ease-out;
}
@keyframes rail-vapour {
  0% {
    opacity: 0;
    transform: scale(0.45);
  }
  12% {
    opacity: 0.72;
  }
  100% {
    opacity: 0;
    transform: translate(55px, -65px) scale(2.5);
  }
}
@keyframes rail-warmth {
  0% {
    opacity: 0.66;
  }
  100% {
    opacity: 1;
  }
}
@keyframes rail-snow {
  0% {
    transform: translate(0, -12px);
    opacity: 0;
  }
  10%,
  88% {
    opacity: 0.9;
  }
  100% {
    transform: translate(32px, 66px);
    opacity: 0;
  }
}
@keyframes rail-drop {
  0% {
    transform: translateY(-21px);
    opacity: 0.36;
  }
  70% {
    transform: translateY(3px);
  }
  100% {
    transform: translateY(0);
    opacity: 1;
  }
}
@keyframes rail-leave {
  to {
    transform: translateX(-43px);
  }
}
@keyframes rail-lift {
  to {
    transform: translateX(-25px);
  }
}
@keyframes rail-bob {
  to {
    transform: translateY(-5px);
  }
}
@keyframes rail-deliver-letter {
  to {
    transform: translateY(37px) scale(0.68);
  }
}
@keyframes rail-echo {
  0%,
  29%,
  100% {
    opacity: 0.14;
  }
  12% {
    opacity: 0.94;
  }
}
@keyframes rail-start {
  to {
    transform: translateX(-21px);
  }
}
@keyframes rail-stamp {
  45%,
  60% {
    transform: translate(50px, 114px);
  }
}
@media (prefers-reduced-motion: reduce) {
  .rail-panorama :deep(*) {
    animation: none !important;
    transition: none !important;
  }
}
</style>
