<script setup lang="ts">
import { computed, useId } from 'vue'
import type { StageProps } from '../stageKit'
import ForestBird from './ForestBird.vue'
import ForestSite from './ForestSite.vue'

const props =
  defineProps<Pick<StageProps, 'book' | 'index' | 'data' | 'passed' | 'ending' | 'selected'>>()
// Only show the identified singer's field mark after the camera stage.
const mark = computed(() => (props.book === 'cet4' ? 'brow' : 'throat'))
const uid = 'forest-' + useId()
const paint = (name: string) => 'url(#' + uid + name + ')'
const href = (name: string) => '#' + uid + name
// Sky, horizon, distant hills, pines, foreground and water.
const palettes = [
  ['#97c4ba', '#ffe3a8', '#95b4a0', '#538578', '#173f40', '#6ca9a3'],
  ['#639b9e', '#f6d79b', '#669894', '#3a726c', '#13373a', '#498586'],
  ['#c9c880', '#ffdfa1', '#abb67d', '#668a64', '#254e46', '#5d8a6c'],
  ['#c88483', '#ffcb81', '#bb8363', '#796760', '#2d3948', '#63959b'],
  ['#3a587f', '#c7b8b2', '#5c7792', '#355272', '#102941', '#457a8b'],
  ['#1b395b', '#dc9b83', '#5b7081', '#2f5467', '#112e41', '#346584'],
  ['#8ecaca', '#ffe891', '#83b19e', '#468270', '#143f40', '#6ea995']
]
const page = computed(() => (props.ending ? 6 : props.index))
const colors = computed(() => palettes[page.value])
const suns = [535, 387, 496, 522, 413, 577, 461]
const alt = [
  '薄雾从林间池塘升起，一座木桥连接两岸的松林',
  '录音机旁，一只青鸟在枝头啼鸣',
  '相机镜头里，两只花纹不同的鸟停在树梢',
  '夕阳下，青鸟越过小溪与守林人的木屋',
  '放大镜对准青鸟脚上的金属环',
  '湖畔的观察手账摊开在星空下',
  '阿青展翅归来，手账里多了一枚青羽纪念章'
]
const focus = computed(() => props.selected.map((id) => props.data.options[id]))
const woods = Array.from({ length: 30 }, (_, i) => ({
  x: i * 32 - 12,
  h: (Math.sin(i * 31.8) + 1) * 0.21 + 0.19 + Math.abs(15 - i) * 0.015
}))
</script>

<template>
  <svg
    class="forest-vista"
    viewBox="0 0 900 240"
    preserveAspectRatio="xMidYMid slice"
    role="img"
    :aria-label="alt[page]"
  >
    <defs>
      <linearGradient :id="uid + 'sky'" x2="0" y2="1">
        <stop :stop-color="colors[0]" />
        <stop offset=".66" :stop-color="colors[1]" />
      </linearGradient>
      <linearGradient :id="uid + 'lake'" x2="0" y2="1">
        <stop :stop-color="colors[1]" />
        <stop offset=".42" :stop-color="colors[5]" />
        <stop offset="1" :stop-color="colors[4]" />
      </linearGradient>
      <linearGradient :id="uid + 'mist'" x2="0" y2="1">
        <stop stop-color="#fff5d8" stop-opacity="0" />
        <stop offset="1" stop-color="#fff5d8" stop-opacity=".54" />
      </linearGradient>
      <radialGradient :id="uid + 'halo'">
        <stop stop-color="#fffbd6" stop-opacity=".82" />
        <stop offset="1" stop-color="#fff2bc" stop-opacity="0" />
      </radialGradient>
      <g :id="uid + 'pine'" fill="currentColor">
        <path d="M-4 0 L-1 -121 L3 0Z" />
        <path
          d="M0 -127 L-9 -98 L-6 -100 L-17 -85 L-9 -87 L-21 -70 L-11 -74 L-28 -53 L-21 -55 L-25 -47 L-16 -48 L-35 -27 L-21 -31 L-39 -13 L-8 -18 L0 -14 L32 -11 L23 -21 L40 -22 L15 -43 L31 -41 L15 -60 L22 -60 L9 -77 L19 -74 L9 -92 L13 -90 L4 -110 L7 -106Z"
        />
        <path
          d="M0 -124 L-7 -98 L-2 -100 L-13 -86 L-4 -88 L-18 -73 L-3 -79 L-26 -54 L-9 -61 L-19 -50 L-4 -53 L-29 -30 L-10 -35 L-32 -16 L-4 -24Z"
          fill="#ffe89e"
          opacity=".14"
        />
      </g>
      <g :id="uid + 'frond'" fill="currentColor">
        <path d="M0 0 Q-10 -52 -70 -92" fill="none" stroke="currentColor" stroke-width="3" />
        <g
          v-for="i in 7"
          :key="i"
          :transform="
            'translate(' +
            -i * i * 1.2 +
            ' ' +
            -i * 12 +
            ') rotate(' +
            -i * 7 +
            ') scale(' +
            (1.06 - i * 0.064) +
            ')'
          "
        >
          <path d="M0 0 Q-22 -4 -34 -28 Q-7 -25 0 0 M1 -1 Q23 -11 25 -37 Q1 -25 1 -1" />
        </g>
      </g>
      <g :id="uid + 'twig'">
        <path
          d="M0 2 C67 -27 157 20 251 6 Q325 -8 480 16 L477 63 Q367 27 280 32 Q208 34 87 7 L0 9Z"
          fill="#553e31"
        />
        <path d="M4 1 Q63 -16 159 4 T339 4 Q284 3 254 10 Q162 17 95 2 L34 0Z" fill="#a88252" />
        <path d="M150 8 Q118 -37 47 -47 Q105 -48 123 -28 L122 -65 Q132 -23 181 10" fill="#5c4834" />
        <path
          d="M95 -38 Q65 -30 42 -49 Q75 -66 95 -38 M116 -36 Q78 -62 89 -86 Q123 -68 116 -36 M122 -56 Q136 -93 161 -88 Q150 -56 122 -56"
          fill="#507952"
        />
        <path
          d="M87 -44 Q58 -19 39 -28 Q48 -51 87 -44 M117 -43 Q91 -91 103 -94 Q129 -75 117 -43"
          fill="#98ae60"
        />
        <path
          d="M208 13 L185 30 L152 34 M197 21 L184 46"
          stroke="#614935"
          stroke-width="4"
          fill="none"
        />
        <g fill="#eb7947">
          <circle cx="152" cy="35" r="7" />
          <circle cx="163" cy="40" r="6" />
          <circle cx="185" cy="45" r="7" />
        </g>
      </g>
      <g :id="uid + 'seal'">
        <path
          d="M-24 22 L-44 78 L-21 66 L-8 84 L1 34 L12 84 L24 65 L45 74 L24 22Z"
          fill="#bc563a"
          stroke="#ffcb6c"
          stroke-width="2"
        />
        <circle r="49" fill="#ba702a" stroke="#6d4929" stroke-width="2" />
        <circle r="44" fill="#ffdc84" stroke="#ffeeb0" stroke-width="4" />
        <circle r="36" fill="#1e6258" stroke="#ac762d" stroke-width="2" />
        <path
          d="M-18 22 Q-22 -15 21 -26 Q26 -17 14 -3 L21 -6 Q18 11 3 10 L8 13 Q0 20 -18 22Z"
          fill="#75cabb"
        />
        <path
          d="M-22 27 Q-1 -1 17 -21 M-8 8 L-6 -8 M-5 5 L11 1"
          stroke="#fff0af"
          fill="none"
          stroke-width="2.5"
        />
        <path
          d="M-23 -22 L-21 -16 L-15 -14 L-21 -12 L-23 -6 L-25 -12 L-31 -14 L-25 -16Z"
          fill="#fff3ae"
        />
      </g>
    </defs>
    <rect width="900" height="240" :fill="paint('sky')" />
    <g v-if="page === 4 || page === 5" fill="#fff8d0">
      <circle
        v-for="n in 34"
        :key="n"
        :cx="(n * 127) % 900"
        :cy="(n * n * 13) % 93"
        :r="0.6 + (n % 3) * 0.3"
      />
    </g>
    <g :transform="'translate(' + suns[page] + ' ' + (page === 3 ? 82 : 64) + ')'">
      <circle r="115" :fill="paint('halo')" />
      <circle :r="page === 4 || page === 5 ? 23 : 36" fill="#fff9d6" />
      <path v-if="page === 5" d="M-13 -20 A23 23 0 0 1 20 12 Q-9 14 -13 -20" :fill="colors[0]" />
    </g>
    <g fill="#fff8e1" opacity=".5" class="forest-fog">
      <path
        d="M168 51 Q227 48 233 43 Q246 40 260 45 Q288 40 309 51Z M352 60 Q376 51 413 59 L479 61Z M487 76 Q536 73 562 69 Q608 61 618 72 L703 76Z"
      />
      <path
        d="M323 35 H420 Q396 28 379 32 Q364 26 352 32Z M493 44 Q515 45 537 41 Q573 36 604 44Z"
      />
    </g>
    <path
      d="M0 29 L178 96 L260 61 L313 89 L375 72 L456 107 L539 85 L573 93 L636 60 L815 95 L900 37 V174 H0Z"
      :fill="colors[2]"
      opacity=".65"
    />
    <path d="M0 71 Q214 42 398 118 Q440 127 559 110 Q752 61 900 58 V171 H0Z" :fill="colors[2]" />
    <g :color="colors[3]">
      <use
        v-for="t in woods"
        :key="t.x"
        :href="href('pine')"
        :transform="
          'translate(' + t.x + ' ' + (147 - Math.abs(t.x - 450) * 0.061) + ') scale(' + t.h + ')'
        "
      />
      <path d="M0 96 Q193 112 368 135 Q510 151 650 125 T900 101 V162 H0Z" fill="currentColor" />
    </g>
    <rect y="91" width="900" height="68" :fill="paint('mist')" opacity=".86" />
    <path d="M56 131 Q223 120 398 136 T844 127 Q629 158 56 131" fill="#fff8de" opacity=".26" />
    <rect y="156" width="900" height="90" :fill="paint('lake')" />
    <path
      d="M0 156 Q127 145 362 158 L242 166 L295 175 L78 184 L0 229Z M900 146 L533 156 L611 162 L560 169 L700 183 L596 189 L900 240Z"
      :fill="colors[3]"
    />
    <g class="forest-ripples" fill="none" stroke="#fff0b8" stroke-linecap="round" opacity=".64">
      <path
        v-for="n in 28"
        :key="n"
        :d="
          'M' +
          (277 + ((n * 137) % 320)) +
          ' ' +
          (159 + ((n * 17) % 70)) +
          ' h' +
          (4 + ((n * 11) % 42))
        "
      />
      <path
        :d="
          'M' +
          (suns[page] - 43) +
          ' 158 h76 m-52 5 h43 m-52 6 h16 m8 0 h38 m-52 5 h37 m-29 7 h22 m-13 5 h13'
        "
        stroke-width="3"
      />
    </g>
    <g
      v-for="side in [1, -1]"
      :key="side"
      :transform="side === 1 ? '' : 'translate(900 0) scale(-1 1)'"
    >
      <use
        v-for="(tree, n) in [
          'translate(182 165) scale(1.42)',
          'translate(225 163) scale(.83)',
          'translate(255 169) scale(1.1)',
          'translate(289 162) scale(.62)',
          'translate(320 157) scale(.42)'
        ]"
        :key="tree"
        :transform="tree"
        :href="href('pine')"
        :color="n % 2 ? colors[3] : colors[4]"
      />
      <path
        d="M0 0 H90 Q143 85 184 151 L251 159 L343 177 L211 182 L282 199 L349 230 L0 240Z"
        :fill="colors[4]"
      />
      <use :href="href('pine')" transform="translate(134 180) scale(1.93)" :color="colors[4]" />
      <use
        :href="href('frond')"
        transform="translate(239 235) scale(-.73 .73)"
        :color="colors[3]"
      />
      <path d="M0 0 H265 L199 11 L139 40 L49 118 L0 131Z" :fill="colors[4]" />
      <use
        :href="href('frond')"
        transform="translate(159 -11) rotate(126) scale(1.15)"
        :color="colors[4]"
      />
    </g>

    <!-- Dawn. The lit recorder moves with the chosen survey station. -->
    <g v-if="page === 0">
      <path d="M241 191 Q441 134 662 187 L663 199 Q444 151 238 202Z" fill="#563d32" />
      <path d="M239 189 Q438 134 664 185" stroke="#c59862" stroke-width="5" fill="none" />
      <g
        v-for="i in 9"
        :key="i"
        :transform="'translate(' + (247 + i * 40) + ' ' + (162 + (i - 5) ** 2 * 1.05) + ')'"
      >
        <path d="M-4 -31 H4 V6 H-4Z M-3 9 H3 V26 H-3Z" fill="#704e37" />
        <path d="M-5 -31 H5" stroke="#e6b875" stroke-width="3" />
      </g>
      <path d="M283 154 Q447 120 611 154" stroke="#6a5038" stroke-width="4" fill="none" />
      <g
        v-for="(site, i) in ['松树林', '木桥', '池塘']"
        :key="site"
        :transform="['translate(320 104)', 'translate(450 118)', 'translate(560 182)'][i]"
      >
        <circle
          v-if="focus.includes(site)"
          class="forest-pulse"
          r="22"
          fill="none"
          stroke="#fff5b5"
          stroke-width="2"
        />
        <path
          d="M0 11 Q-19 -11 0 -14 Q19 -11 0 11Z"
          :fill="focus.includes(site) ? '#bf5530' : '#215755'"
          stroke="#ffecad"
          stroke-width="1.6"
        />
        <circle r="3.5" cy="-4.5" fill="#ffe993" />
      </g>
      <ForestBird v-if="passed" flying transform="translate(416 75) scale(.46)" />
      <path
        v-else
        d="M433 57 q8 -1 11 5 q3 -7 10 -8 M467 46 q4 -1 8 3 q4 -6 9 -5 M414 70 q6 -2 9 2 q3 -6 9 -7"
        stroke="#2d5554"
        stroke-width="2"
        fill="none"
      />
    </g>

    <!-- The recorder lights meter the number of clips on the tape. -->
    <g v-else-if="page === 1">
      <use :href="href('twig')" transform="translate(344 166) scale(1.22)" />
      <ForestBird transform="translate(505 166) scale(1.06)" singing />
      <g
        transform="translate(405 77)"
        fill="none"
        stroke="#fff2ab"
        stroke-linecap="round"
        stroke-width="3"
      >
        <path
          v-for="n in 3"
          :key="n"
          d="M-13 -11 Q-23 2 -12 14"
          class="forest-call"
          :style="{ animationDelay: n * 0.22 + 's' }"
          :transform="'scale(' + n * 0.8 + ')'"
        />
      </g>
      <g transform="translate(363 155) rotate(-10)">
        <path
          d="M-12 -2 V-27 Q-12 -48 0 -48 Q12 -48 12 -27 V-2"
          fill="#253e40"
          stroke="#bbba88"
          stroke-width="2"
        />
        <path
          v-for="n in 5"
          :key="n"
          :d="'M-8 ' + (-39 + 5 * n) + ' H8'"
          stroke="#829879"
          stroke-width="2"
        />
        <rect
          x="-28"
          width="56"
          height="79"
          rx="8"
          fill="#263c3e"
          stroke="#9c9a70"
          stroke-width="3"
        />
        <rect x="-20" y="8" width="40" height="23" rx="3" fill="#95d6a8" />
        <path
          d="M-18 20 H-12 L-9 13 L-5 26 L-2 17 L1 23 L4 18 L7 25 L10 12 L14 20 H18"
          stroke="#30504b"
          stroke-width="2"
          fill="none"
        />
        <circle
          v-for="n in 3"
          :key="n"
          :cx="(n - 2) * 12"
          cy="39"
          r="3.1"
          :fill="n <= selected.length ? '#ffc166' : '#738679'"
        />
        <circle cy="57" r="10" :fill="passed ? '#8bdca3' : '#c96445'" />
      </g>
    </g>
    <g v-else-if="page === 2">
      <use :href="href('twig')" transform="translate(67 155) scale(1.7 1.1)" />
      <ForestBird mark="brow" transform="translate(378 162) scale(.91)" />
      <ForestBird mark="throat" transform="translate(541 161) scale(-.8 .8)" />
      <path
        d="M300 56 V30 H332 M568 30 H600 V56 M300 184 V210 H332 M568 210 H600 V184"
        stroke="#fffbd5"
        stroke-width="3"
        fill="none"
      />
      <circle cx="450" cy="119" r="7" stroke="#fff7cb" stroke-width="2" fill="none" />
      <g
        v-for="(text, n) in ['眼上', '喉']"
        :key="text"
        :transform="'translate(' + (366 + 181 * n) + ' 101)'"
      >
        <circle
          v-if="focus.some((value) => value.includes(text))"
          r="56"
          fill="none"
          :stroke="passed ? '#fff8a8' : '#ffffe7'"
          stroke-width="2"
          stroke-dasharray="12 5"
        />
      </g>
      <rect
        v-if="passed"
        width="900"
        height="240"
        class="forest-flash"
        fill="#fffbdf"
        opacity="0"
      />
    </g>
    <g v-else-if="page === 3">
      <path
        d="M245 150 Q290 133 360 147 L427 174 L369 183 L380 192 L257 186Z M451 196 Q493 169 645 159 L737 244 H468Z"
        fill="#748662"
      />
      <ForestSite site="木屋屋顶" transform="translate(276 99) scale(1.19)" />
      <ForestSite site="围栏" transform="translate(552 138) scale(1.06)" />
      <ForestSite site="大门" transform="translate(470 150) scale(.92)" />
      <path
        d="M317 106 Q402 -14 493 64 T644 54"
        stroke="#fff5c3"
        fill="none"
        stroke-dasharray="6 6"
        stroke-width="2.5"
        class="forest-flight-route"
      />
      <g
        :transform="
          'translate(' +
          (passed ? 565 : 406 + selected.length * 32) +
          ' ' +
          (passed ? 100 : 84) +
          ')'
        "
      >
        <ForestBird flying :mark="mark" transform="scale(-.71 .71)" />
      </g>
    </g>
    <g v-else-if="page === 4">
      <use :href="href('twig')" transform="translate(244 181) scale(1.3)" />
      <ForestBird :mark="mark" transform="translate(431 197) scale(1.55)" />
      <g transform="translate(526 141) rotate(-14)">
        <path d="M32 32 L99 108" stroke="#342f31" stroke-width="22" stroke-linecap="round" />
        <path d="M35 38 L93 104" stroke="#ae754a" stroke-width="11" stroke-linecap="round" />
        <circle r="59" fill="#174553" stroke="#e3b669" stroke-width="6" />
        <circle r="54" fill="#285a61" stroke="#fff1b5" stroke-width="2" />
        <path
          d="M-42 -23 Q0 -34 43 -22 V23 Q2 33 -42 23Z"
          fill="#f3cc82"
          stroke="#a77a47"
          stroke-width="2"
        />
        <path
          d="M-41 -20 Q0 -31 42 -19 M-41 20 Q0 30 42 20"
          fill="none"
          stroke="#fff9ca"
          stroke-width="3"
        />
        <text
          x="0"
          y="8"
          text-anchor="middle"
          fill="#583f32"
          font-family="monospace"
          font-size="23"
          font-weight="bold"
        >
          {{ focus[0] || 'F ··' }}
        </text>
        <path d="M36 -17 L32 10 L39 20" fill="none" stroke="#ab8656" stroke-width="1.5" />
        <path
          d="M-45 11 A46 46 0 0 1 1 -46"
          stroke="#f6ffff"
          stroke-width="6"
          opacity=".5"
          fill="none"
          stroke-linecap="round"
        />
        <path
          v-if="passed"
          d="M-10 36 L-3 43 L11 31"
          fill="none"
          stroke="#b2fbad"
          stroke-width="4"
        />
      </g>
    </g>
    <g v-else>
      <path d="M0 220 L385 151 L907 193 V240 H0Z" fill="#503e35" />
      <g
        :transform="
          ending ? 'translate(445 148) rotate(-6) scale(.87)' : 'translate(445 136) rotate(-6)'
        "
      >
        <path d="M-165 -73 H165 V88 H-165Z" fill="#613d2b" stroke="#aa7f47" stroke-width="6" />
        <path
          d="M-156 -74 Q-62 -93 0 -67 Q70 -90 156 -74 V79 Q78 63 0 84 Q-65 63 -156 79Z"
          fill="#f5dfa5"
          stroke="#c0986e"
          stroke-width="3"
        />
        <path d="M0 -67 Q-5 9 0 84" stroke="#bc9c6c" stroke-width="3" fill="none" />
        <path
          v-for="n in 8"
          :key="n"
          :d="'M20 ' + (-71 + 16 * n) + ' q62 -8 111 1'"
          fill="none"
          stroke="#c4b184"
          stroke-width="1.25"
        />
        <path d="M-138 34 Q-65 12 -16 31 L-27 35 L-61 32 L-106 35Z" fill="#705739" />
        <ForestBird :mark="mark" transform="translate(-83 27) scale(.58)" />
        <path
          d="M-127 51 H-82 M-72 51 H-60 M-53 51 H-36 M-116 57 H-70"
          stroke="#94744f"
          stroke-width="2"
        />
        <g v-if="!ending">
          <path
            d="M19 40 Q44 10 50 22 T81 5 T114 -24"
            stroke="#59917b"
            stroke-dasharray="5 4"
            stroke-width="2.4"
            fill="none"
          />
          <ForestSite site="池塘" transform="translate(23 14) scale(.66)" />
          <ForestSite site="松树林" transform="translate(76 -59) scale(.59)" />
          <circle
            v-for="n in selected.length"
            :key="n"
            :cx="n === 1 ? 21 : 126"
            :cy="n === 1 ? 42 : -18"
            r="6"
            fill="#c75135"
            stroke="#fff1b6"
            stroke-width="2"
          />
        </g>
        <use
          v-if="passed || ending"
          :href="href('seal')"
          :transform="ending ? 'translate(77 -9)' : 'translate(136 46) scale(.62)'"
        />
      </g>
      <ForestBird v-if="ending" :mark="mark" flying transform="translate(424 67) scale(-.62 .55)" />
    </g>

    <g v-for="s in [1, -1]" :key="s" :transform="s === 1 ? '' : 'translate(900 0) scale(-1 1)'">
      <path d="M0 81 Q115 189 211 180 Q273 201 377 240 H0Z" :fill="colors[4]" />
      <use
        :href="href('frond')"
        transform="translate(201 249) rotate(19) scale(1.04)"
        color="#36715d"
      />
      <use
        :href="href('frond')"
        transform="translate(253 250) rotate(-8) scale(.85)"
        color="#497f65"
      />
      <use :href="href('frond')" transform="translate(280 248) scale(-.56 .6)" color="#659261" />
      <use :href="href('frond')" transform="translate(311 253) scale(.38)" color="#8ca961" />
      <use :href="href('frond')" transform="translate(83 267) scale(-1.7 1.7)" color="#112f35" />
      <use :href="href('frond')" transform="translate(11 247) scale(-2 2)" color="#234f45" />
    </g>
    <g class="forest-pollen" fill="#fff5b6">
      <circle
        v-for="n in passed ? 30 : 15"
        :key="n"
        :cx="193 + ((n * 89) % 525)"
        :cy="15 + ((n * n * 13) % 214)"
        :r="(n % 3) * 0.65 + 0.7"
        opacity=".8"
      />
    </g>
    <g v-if="passed || ending" fill="#fff9b0">
      <path
        v-for="n in 6"
        :key="n"
        d="M0 -9 Q1 -1 7 0 Q1 1 0 9 Q-1 1 -7 0 Q-1 -1 0 -9"
        :transform="'translate(' + (285 + ((n * 109) % 350)) + ' ' + (36 + ((n * 43) % 160)) + ')'"
      />
    </g>
  </svg>
</template>

<style scoped>
.forest-vista {
  display: block;
  width: 100%;
  height: 100%;
  background: #518178;
}
@media (prefers-reduced-motion: no-preference) {
  .forest-ripples {
    animation: forest-glints 4s ease-in-out infinite alternate;
  }
  .forest-fog {
    animation: forest-drift 18s linear infinite alternate;
  }
  .forest-call,
  .forest-pulse {
    animation: forest-echo 2s ease-out infinite;
  }
  .forest-pollen {
    animation: forest-float 7s ease-in-out infinite alternate;
  }
  .forest-flash {
    animation: forest-shutter 0.5s ease-out;
  }
  .forest-flight-route {
    animation: forest-flight 3s linear infinite;
  }
  @keyframes forest-glints {
    to {
      transform: translateX(10px);
      opacity: 0.32;
    }
  }
  @keyframes forest-drift {
    to {
      transform: translateX(-60px);
    }
  }
  @keyframes forest-echo {
    0%,
    80%,
    100% {
      opacity: 0.2;
    }
    40% {
      opacity: 1;
    }
  }
  @keyframes forest-float {
    to {
      transform: translate(14px, -19px);
      opacity: 0.4;
    }
  }
  @keyframes forest-shutter {
    from {
      opacity: 0.84;
    }
  }
  @keyframes forest-flight {
    to {
      stroke-dashoffset: -48;
    }
  }
}
</style>
