<script setup lang="ts">
import { computed, useId } from 'vue'
import type { StageProps } from '../stageKit'
import ClockBird from './ClockBird.vue'
import ClockCity from './ClockCity.vue'
import ClockDial from './ClockDial.vue'
import ClockGear from './ClockGear.vue'
import ClockGlyph from './ClockGlyph.vue'

const props =
  defineProps<Pick<StageProps, 'index' | 'passed' | 'selected' | 'order' | 'ending' | 'stage'>>()
const uid = 'cw-' + useId()
const paint = (name: string) => 'url(#' + uid + name + ')'
const solved = computed(() => props.passed || props.ending)
const chosen = computed(() => props.selected[0])
const minutes = computed(() => (chosen.value === undefined ? 540 : 550 + chosen.value * 5))
const title = computed(() =>
  props.ending
    ? '新的一天，诺拉与黄铜鸟合唱'
    : props.stage.title + (props.passed ? '，机关已复原' : '，等待修复')
)
const ray = 'M0 -12L2 -2L10 0L2 2L0 12L-2 2L-10 0L-2 -2Z'
const ribbon = Array.from(
  { length: 28 },
  (_, k) => 'M' + (k * 7 - 95) + ' -29v4 M' + (k * 7 - 95) + ' 25v4'
).join('')
</script>

<template>
  <svg
    class="cw-scene"
    viewBox="0 0 1080 220"
    preserveAspectRatio="xMidYMid slice"
    role="img"
    :aria-label="title"
    :class="{ 'cw-solved': solved }"
  >
    <defs>
      <linearGradient :id="uid + 'bronze'" x2="0" y2="1">
        <stop stop-color="#ffe7a0" />
        <stop offset=".16" stop-color="#ebb55f" />
        <stop offset=".5" stop-color="#a65d37" />
        <stop offset=".64" stop-color="#dd9450" />
        <stop offset="1" stop-color="#67332c" />
      </linearGradient>
      <linearGradient :id="uid + 'wood'" x2=".15" y2="1">
        <stop stop-color="#8f4430" />
        <stop offset=".6" stop-color="#542926" />
        <stop offset="1" stop-color="#301f24" />
      </linearGradient>
      <linearGradient :id="uid + 'glass'" x2=".6" y2="1">
        <stop stop-color="#9deedd" />
        <stop offset=".44" stop-color="#267981" />
        <stop offset="1" stop-color="#133249" />
      </linearGradient>
      <linearGradient :id="uid + 'page'" x2=".05" y2="1">
        <stop stop-color="#ffeaba" />
        <stop offset=".4" stop-color="#fff5cf" />
        <stop offset="1" stop-color="#dfa261" />
      </linearGradient>
      <radialGradient :id="uid + 'aura'">
        <stop stop-color="#ffed9e" stop-opacity=".97" />
        <stop offset=".41" stop-color="#ffd570" stop-opacity=".43" />
        <stop offset="1" stop-color="#fca25d" stop-opacity="0" />
      </radialGradient>
      <g :id="uid + 'singers'" stroke="#603c34" stroke-width="2" fill="#263845">
        <path
          d="M-56 31L-50 7Q-48 3 -33 0L-32 -7Q-47 -8 -41 -25Q-45 -40 -26 -35Q-13 -30 -20 -24L-16 -17L-20 -16Q-17 -6 -25 -6L-24 1L-12 7L-9 31Z"
        />
        <path
          d="M56 31L50 7Q48 3 33 0L32 -7L49 -5Q41 -11 44 -26Q40 -40 27 -37Q17 -34 20 -25L16 -18L20 -17Q17 -7 25 -6L24 1L12 7L9 31Z"
        />
        <path d="M0 31V-7M-7 -5A7 7 0 0 0 7 -5 M-6 30H6" fill="none" stroke-width="3.5" />
        <rect x="-4.8" y="-22" width="9.6" height="17" rx="5" :fill="paint('bronze')" />
        <path d="M-4 -16H2 M-4 -12H2" />
      </g>
      <g :id="uid + 'reel'" stroke="#61372a" stroke-width="2">
        <circle r="39" fill="#2f2727" stroke-width="5" />
        <circle r="36" fill="none" stroke="#e1a663" stroke-width="1.5" />
        <circle
          v-for="n in 6"
          :key="n"
          :transform="'rotate(' + n * 60 + ')'"
          cy="-23"
          r="8.2"
          :fill="paint('bronze')"
        />
        <circle r="10" :fill="paint('bronze')" />
        <circle r="4" fill="#8ad3cc" />
      </g>
      <g :id="uid + 'bolt'" fill="#f3cd6e" stroke="#522f2b" stroke-width="1.5">
        <circle r="4" />
        <path d="M-2 2L2 -2" />
      </g>
      <g :id="uid + 'socket'">
        <circle r="25" :fill="paint('bronze')" stroke="#583630" stroke-width="2.6" />
        <circle r="21" fill="#183548" stroke="#ffe4a0" stroke-width="1.4" />
        <path d="M-7 0H7M0 -7V7" stroke="#62929a" stroke-width="3" />
      </g>
      <g :id="uid + 'note'" fill="#fff3a3" stroke="#b57439" stroke-width="1">
        <path d="M0 0V-20Q10 -18 9 -10L4 -13V0Z" />
        <ellipse cy="1" rx="6" ry="4" />
      </g>
    </defs>
    <ClockCity :index="index" :solved="solved" :ending="ending" />
    <g transform="translate(540 110)">
      <ellipse cy="87" rx="158" ry="15" fill="#0b2330" opacity=".8" />
      <circle r="141" :fill="paint('aura')" :opacity="solved ? 1 : 0.45" />
      <g v-if="solved" class="cw-radiance" fill="#ffde78" opacity=".34">
        <path
          v-for="n in 20"
          :key="n"
          :transform="'rotate(' + 18 * n + ')'"
          d="M-4 -56L0 -137L4 -56Z"
        />
      </g>
      <g v-if="ending" class="cw-appear">
        <path
          d="M-154 89L-146 74H145L154 89Z M-138 74L-132 61H130L138 74Z"
          :fill="paint('wood')"
          stroke="#ffdf8a"
          stroke-width="2"
        />
        <g transform="translate(43 -3)" stroke="#502f32" stroke-width="2.3" stroke-linejoin="round">
          <path d="M-29 -42Q-61 28 -6 28Q36 27 42 -2L27 -8L23 -45Z" fill="#542d2d" />
          <path d="M-9 28V61H-27Q-32 68 -23 68H-2L4 28 M19 28V61H7L5 68H25L30 28" fill="#442d2a" />
          <path d="M-14 -17Q-22 12 -39 42Q-3 59 46 40L27 -10L14 -19Z" fill="#206373" />
          <path d="M-33 33Q0 48 41 33M3 -4V30" fill="none" stroke="#ffc56c" />
          <path
            d="M-12 -15Q-22 -5 -51 -3L-53 7Q-18 14 -7 0 M22 -7L38 12L52 6L46 -1L32 -13"
            fill="#30888d"
          />
          <path d="M-52 4L-71 -3L-69 -7L-51 -5 M47 -1L58 -13Q68 -8 52 6" fill="#ffcc8a" />
          <path d="M-9 -29V-13L10 -14L8 -30" fill="#ee9a5d" />
          <path d="M-23 -58Q-41 -28 -14 -21Q8 -14 20 -43L13 -65Z" fill="#ffcd89" />
          <path
            d="M-6 -60Q-17 -40 -33 -48Q-33 -73 -6 -74Q33 -76 32 -36L39 -25Q6 -25 -6 -60Z"
            fill="#783d30"
          />
          <path
            d="M-25 -42q3 3 6 0m8 -1q3 3 7 -1M-19 -34q4 5 9 -1"
            fill="none"
            stroke-linecap="round"
          />
          <path
            d="M-18 -19Q-3 -11 14 -19L18 -8Q-8 0 -20 -10Z M16 -13Q44 -25 78 -12L67 -7L75 -3Q42 -10 15 -5Z"
            fill="#e04e32"
          />
          <ClockGear
            transform="translate(15 -56) scale(.19)"
            color="#ffd17b"
            stroke="none"
            :teeth="11"
          />
        </g>
        <ClockBird transform="translate(-78 -44) scale(-.53 .53)" singing flying />
        <use
          v-for="n in 4"
          :key="n"
          :href="'#' + uid + 'note'"
          :transform="'translate(' + (-43 + n * 10) + ' ' + (-42 - n * 6) + ') scale(.65)'"
        />
      </g>
      <g v-else-if="index === 0" stroke="#62392b" stroke-width="2.4">
        <g transform="rotate(5)">
          <rect x="-117" y="-77" rx="11" width="234" height="155" :fill="paint('wood')" />
          <path
            d="M-108 -67Q-50 -76 0 -59Q54 -74 108 -65V65Q64 52 0 69Q-40 54 -108 67Z"
            :fill="paint('page')"
          />
          <path
            d="M0 -59V69M-99 -56H-50M-96 -47H-58M68 41H96M62 50H98"
            fill="none"
            stroke="#b9824a"
          />
          <circle r="62" fill="none" stroke="#c69956" stroke-dasharray="2 5" />
          <path d="M65 -72V-28L75 -37L86 -28V-72" fill="#ab4635" />
        </g>
        <g transform="translate(10 1)">
          <ClockBird :rings="chosen === undefined ? 5 : chosen + 2" :singing="solved" />
        </g>
        <g v-if="solved" transform="translate(-79 -20) rotate(-18)">
          <rect x="-30" y="-20" width="60" height="40" rx="3" fill="#fff4d0" />
          <path d="M-30 -19L0 3L30 -19" fill="#fbeab4" />
          <circle r="6" fill="#b83e2d" />
        </g>
      </g>
      <g v-else-if="index === 1">
        <g v-for="sign in [-1, 1]" :key="sign" :transform="'scale(' + sign + ' 1)'">
          <path
            d="M0 23Q98 3 138 -75Q195 15 335 20"
            stroke="#502f2b"
            stroke-width="5"
            fill="none"
          />
          <path
            v-for="n in 8"
            :key="n"
            :d="'M' + 16 * n + ' ' + (21 - n * 3.2 - n * n * 0.76) + 'V40'"
            stroke="#794333"
            stroke-width="2"
          />
          <path
            d="M122 90V-57L113 -59L138 -85L163 -59L154 -57V90Z"
            fill="#254556"
            stroke="#c68349"
            stroke-width="3"
          />
          <path d="M122 -53H154M126 -24H150M122 17H154" stroke="#edb961" stroke-width="4" />
          <path d="M134 10V-17H142V10Z M133 -32V-47H143V-32Z" fill="#ffd27c" />
        </g>
        <path
          d="M-300 32H300V57H116Q0 -13 -116 57H-300Z"
          :fill="paint('wood')"
          stroke="#ffc26a"
          stroke-width="3"
        />
        <ClockBird transform="translate(-14 -28) scale(.76)" :singing="solved" />
        <g v-if="solved" transform="translate(-81 -18) rotate(23)" class="cw-ticket">
          <path
            d="M-20 -12H20V-5Q11 0 20 5V12H-20V5Q-11 0 -20 -5Z"
            fill="#ffeaa1"
            stroke="#8f532e"
            stroke-width="2"
          />
          <path d="M-11 -4H4M-11 2H4M9 -11V11" stroke="#70372b" stroke-width="2" />
        </g>
      </g>
      <g v-else-if="index === 2" stroke="#623624" stroke-width="2.5">
        <rect x="-143" y="-60" width="286" height="145" rx="6" :fill="paint('wood')" />
        <path d="M-149 -60V-68H-65Q0 -116 65 -68H149V-60Z" :fill="paint('bronze')" />
        <ClockGear
          transform="translate(0 -75) scale(.22)"
          :teeth="12"
          color="#f0bb63"
          stroke="none"
        />
        <g
          v-for="(id, pos) in order"
          :key="id"
          :transform="'translate(' + (pos - 1.5) * 69 + ' 10)'"
        >
          <rect x="-30" y="-61" width="60" height="122" rx="4" fill="#1b2732" stroke="#e4a154" />
          <g v-if="selected.includes(id)">
            <path d="M-29 -58L-38 -46V50L-29 59Z" :fill="paint('bronze')" />
            <path :d="ray" transform="translate(0 18) scale(1.5)" fill="#fff182" stroke="none" />
            <g v-if="solved" transform="translate(0 20)">
              <g v-if="selected.indexOf(id) === 0" transform="rotate(12)">
                <rect
                  x="-21"
                  y="-17"
                  width="42"
                  height="34"
                  :fill="paint('glass')"
                  stroke="#ffe5b0"
                />
                <path d="M-16 6L5 -14 M-12 10L10 -12" stroke="#e1fff3" />
              </g>
              <g v-else transform="rotate(-22)">
                <rect x="-16" y="-20" rx="4" width="32" height="40" :fill="paint('page')" />
                <path d="M-9 -14V14M8 -14V14" stroke-dasharray="3 4" />
              </g>
            </g>
          </g>
          <g v-else>
            <rect x="-27" y="-58" width="54" height="116" rx="3" :fill="paint('glass')" />
            <path d="M-19 6H19M-15 14H15M-16 21H16M-7 38H7V45H-7Z" :fill="paint('bronze')" />
          </g>
          <ClockGlyph transform="translate(0 -28) scale(.85)" :index="index" :option="id" />
        </g>
      </g>
      <g v-else-if="index === 3">
        <path
          d="M-119 -48L-94 -56L-76 -79H64L80 -58H114L132 -39V58L116 74H-115L-132 60V-34Z"
          :fill="paint('wood')"
          stroke="#dc994f"
          stroke-width="3"
        />
        <rect x="-117" y="-66" width="28" height="14" rx="4" :fill="paint('bronze')" />
        <rect
          x="-126"
          y="-36"
          width="252"
          height="80"
          rx="6"
          :fill="paint('glass')"
          stroke="#e9b060"
          stroke-width="2"
        />
        <path
          d="M-124 21L-75 -34H-56L-112 32Z M67 16L110 -34H123L73 30Z"
          fill="#ddfff3"
          opacity=".23"
        />
        <g v-for="s in [1, -1]" :key="s" :transform="'translate(' + s * 103 + ' 3)'">
          <ClockGear transform="scale(.38)" :teeth="13" color="#ebaa51" />
          <use :href="'#' + uid + 'bolt'" y="-29" />
          <use :href="'#' + uid + 'bolt'" y="29" />
        </g>
        <g transform="scale(1.76)">
          <ClockGear :class="{ 'cw-wheel': solved }" color="#d99545" :teeth="28" />
        </g>
        <ClockDial v-if="!solved" large transform="scale(1.41)" :minutes="minutes" />
        <g v-else>
          <circle r="72" :fill="paint('page')" stroke="#4b3031" stroke-width="4" />
          <use :href="'#' + uid + 'singers'" />
          <use
            v-for="n in 3"
            :key="n"
            :href="'#' + uid + 'note'"
            :transform="'translate(' + (n - 2) * 9 + ' ' + (-32 - n * 5) + ') scale(.6)'"
          />
        </g>
      </g>
      <g v-else-if="index === 4">
        <rect
          x="-125"
          y="-73"
          width="250"
          height="152"
          rx="17"
          :fill="paint('wood')"
          stroke="#efa554"
          stroke-width="4"
        />
        <rect
          x="-102"
          y="-58"
          rx="7"
          width="204"
          height="118"
          fill="#163645"
          stroke="#cea05d"
          stroke-width="2"
        />
        <g v-for="x in [-1, 1]" :key="x" :transform="'translate(' + x * 103 + ' -22)'">
          <use :href="'#' + uid + 'reel'" :class="{ 'cw-wheel': solved }" />
        </g>
        <path
          d="M-70 -25Q-37 -50 0 -21Q37 -50 70 -25"
          fill="none"
          stroke="#efb75f"
          stroke-width="3"
        />
        <path
          d="M-97 5L-126 34V73H126V34L97 5Z"
          :fill="paint('page')"
          stroke="#743e2b"
          stroke-width="3"
        />
        <path :d="ribbon" transform="translate(0 40)" stroke="#583929" stroke-width="3" />
        <g v-for="n in 3" :key="n" :transform="'translate(' + (n - 2) * 66 + ' 40)'">
          <path d="M-32 -33V33" stroke="#9d6139" stroke-dasharray="3 5" stroke-width="1.5" />
          <ClockGlyph
            v-if="selected[n - 1] !== undefined"
            transform="scale(.77)"
            :index="index"
            :option="selected[n - 1]"
            active
          />
          <path v-else d="M-16 0H16" stroke="#c28549" stroke-dasharray="3 4" stroke-width="4" />
        </g>
        <g v-if="solved" fill="#efecb6">
          <rect
            v-for="n in 21"
            :key="n"
            :x="n * 5 - 55"
            :y="-16 - ((n * 7) % 11)"
            width="2.8"
            :height="((n * 7) % 11) * 2 + 5"
          />
        </g>
      </g>
      <g v-else-if="index === 5">
        <g stroke="#4f302d" stroke-width="3.5" fill="none">
          <path
            d="M29 7Q99 6 91 -54C87 -92 34 -85 -2 -79L7 -37Q61 -58 64 -31Q66 -10 29 -12Z"
            :fill="paint('bronze')"
          />
          <path d="M34 -3Q100 -14 76 -58" />
          <path d="M-70 -80Q-30 -101 14 -68L38 -41L8 -30Q-32 -5 -63 9Z" :fill="paint('bronze')" />
          <g transform="translate(-57 -40) rotate(-30)">
            <ellipse rx="61" ry="43" :fill="paint('wood')" stroke="#f5be66" stroke-width="6" />
            <ellipse rx="51" ry="34" fill="#47272a" stroke="#cb7438" />
            <path
              v-for="n in 12"
              :key="n"
              :transform="'scale(1 .68) rotate(' + 30 * n + ')'"
              d="M0 -55L-8 -14L-2 -11L0 -46L7 -50Z"
              fill="#b55d32"
              stroke="none"
            />
            <ellipse rx="15" ry="9" fill="#171d2c" />
          </g>
          <rect x="-100" y="5" width="200" height="75" rx="6" :fill="paint('wood')" />
          <rect
            x="-86"
            y="10"
            width="172"
            height="63"
            rx="6"
            fill="#162c3b"
            stroke="#ffc974"
            stroke-width="2"
          />
          <path d="M-107 7H107M-111 81H111" stroke-width="8" stroke="#794229" />
          <path d="M-107 3H107M-111 77H111" stroke-width="3" stroke="#fac46d" />
          <path d="M107 42H126V63H139" stroke="#e8a853" stroke-width="5" />
          <circle cx="139" cy="63" r="6" fill="#743f32" />
        </g>
        <g v-for="s in [-1, 1]" :key="s" :transform="'translate(' + s * 39 + ' 42)'">
          <use :href="'#' + uid + 'socket'" />
          <ClockGlyph
            v-if="selected[s === -1 ? 0 : 1] !== undefined"
            :index="index"
            :option="selected[s === -1 ? 0 : 1]"
            active
            transform="scale(.74)"
          />
        </g>
        <path
          v-if="solved"
          d="M-126 -75Q-153 -43 -129 -7M-137 -84Q-173 -43 -142 0"
          stroke="#fff199"
          fill="none"
          stroke-width="4"
          stroke-linecap="round"
        />
      </g>
      <g v-else-if="index === 6">
        <path
          d="M-125 71V-45L-113 -63H-89L-70 -81H-22L-10 -63H112L125 -50V71Z"
          :fill="paint('wood')"
          stroke="#d6843e"
          stroke-width="4"
        />
        <g
          v-for="side in [-1, 1]"
          :key="side"
          :transform="'translate(' + side * 49 + ' 6) rotate(' + side * 6 + ')'"
        >
          <rect
            x="-50"
            y="-65"
            width="100"
            height="136"
            rx="4"
            :fill="paint('page')"
            stroke="#864927"
            stroke-width="2.2"
          />
          <path
            d="M-36 -49H36M-36 -40H7M-32 33H35M-32 44H23M-31 53H34"
            stroke="#9c6942"
            stroke-width="3"
          />
          <g v-if="solved || side === -1" fill="#295668">
            <path d="M-26 22Q-23 -3 -9 -1L-8 -7A14 14 0 1 1 8 -7L9 -1Q23 -3 26 22Z" />
            <path v-if="side === 1" d="M-13 -23Q-12 -2 -23 -5L-8 3L16 1L23 -5Q12 -11 13 -23Z" />
          </g>
          <path
            v-else
            d="M-29 24L27 -21M-19 24L30 -16M-31 17L17 -23"
            stroke="#ae4f36"
            stroke-width="4"
          />
        </g>
        <g transform="translate(0 36)">
          <use :href="'#' + uid + 'socket'" />
          <ClockGlyph
            v-if="chosen !== undefined"
            :index="index"
            :option="chosen"
            transform="scale(.67)"
          />
        </g>
        <g v-if="solved" transform="translate(80 34) rotate(-16)">
          <circle r="26" fill="#20605b" stroke="#fbce6b" stroke-width="4" />
          <path d="M-12 0L-3 10L15 -10" stroke="#ffe891" fill="none" stroke-width="5" />
        </g>
      </g>
      <g v-else-if="index === 7" stroke="#63352b" stroke-width="2.5">
        <path
          d="M-98 22V-60L-83 -80H83L98 -60V22Z"
          :fill="paint('wood')"
          stroke="#e7a556"
          stroke-width="4"
        />
        <path d="M-82 7V-49L-72 -67H72L82 -49V7Z" :fill="paint('glass')" stroke="#e3ad62" />
        <circle r="41" cy="-30" :fill="paint('aura')" stroke="none" />
        <g v-for="s in [-1, 1]" :key="s" :transform="'translate(' + s * 61 + ' -32)'">
          <ClockGear color="#e2aa5b" transform="scale(.35)" stroke="none" :teeth="13" />
        </g>
        <ClockBird
          :transform="solved ? 'translate(-48 -48) scale(.69)' : 'translate(0 -27) scale(.57)'"
          :flying="solved"
          :singing="solved"
        />
        <path d="M-128 32L-100 7H100L128 32V81H-128Z" :fill="paint('wood')" />
        <path d="M-128 32H128M-128 80H128" stroke="#ffc66b" stroke-width="4" />
        <path
          v-for="n in 23"
          :key="n"
          :d="'M' + (n - 12) * 8 + ' 12v14'"
          :stroke="n % 3 === 0 ? '#a6653d' : '#f6ce80'"
          stroke-width="5"
        />
        <g transform="translate(121 -8) scale(.92)">
          <ClockGlyph :index="7" :option="0" :class="{ 'cw-wheel': solved }" />
        </g>
      </g>
      <g v-else>
        <g v-for="s in [-1, 1]" :key="s" :transform="'translate(' + s * 103 + ' 4) scale(.85)'">
          <ClockGear class="cw-wheel" color="#ba7642" />
        </g>
        <g transform="translate(0 -14) scale(1.84)">
          <ClockGear color="#eea850" class="cw-beat" :teeth="32" />
        </g>
        <g transform="translate(0 -14) scale(1.55)">
          <ClockDial large :minutes="solved ? 720 : 719" />
        </g>
        <path
          d="M-103 78Q0 102 103 78L119 38L99 24Q0 66 -99 24L-119 38Z"
          :fill="paint('wood')"
          stroke="#e1a357"
          stroke-width="3"
        />
      </g>
      <g v-if="!ending && [1, 7, 8].includes(index)">
        <g
          v-for="n in 3"
          :key="n"
          :transform="'translate(' + (n - 2) * 66 + ' ' + (index === 8 && n === 2 ? 64 : 55) + ')'"
        >
          <use :href="'#' + uid + 'socket'" />
          <g v-if="selected[n - 1] !== undefined" :key="selected[n - 1]" class="cw-appear">
            <circle
              r="21"
              :fill="index === 8 ? '#133848' : '#ffdea3'"
              stroke="#a35732"
              stroke-width="2"
            />
            <ClockGlyph transform="scale(.64)" :index="index" :option="selected[n - 1]" active />
          </g>
        </g>
      </g>
      <g v-if="solved && !ending && [4, 5, 7].includes(index)">
        <g
          v-for="n in 4"
          :key="n"
          :transform="'translate(' + (n * 12 + 79) + ' ' + (-n * 8 - 25) + ')'"
        >
          <use
            :href="'#' + uid + 'note'"
            class="cw-note"
            :style="{ animationDelay: -n * 0.42 + 's' }"
          />
        </g>
      </g>
      <g v-if="solved" fill="#fff4b7">
        <g
          v-for="n in 18"
          :key="n"
          :transform="
            'translate(' +
            (n % 2 === 0 ? 1 : -1) * (83 + ((n * 47) % 150)) +
            ' ' +
            (((n * 93) % 182) - 93) +
            ') scale(' +
            (0.4 + (n % 4) * 0.17) +
            ')'
          "
        >
          <path :d="ray" class="cw-spark" :style="{ animationDelay: -n * 0.3 + 's' }" />
        </g>
      </g>
    </g>
  </svg>
</template>

<style scoped>
.cw-scene {
  display: block;
  width: 100%;
  height: 100%;
  overflow: hidden;
  isolation: isolate;
}
.cw-wheel,
.cw-radiance {
  animation: cw-wind 12s linear infinite;
}
.cw-radiance {
  animation-duration: 27s;
}
.cw-beat {
  animation: cw-wind 90s steps(60) infinite;
}
.cw-solved .cw-beat {
  animation: cw-wind 9s linear infinite;
}
.cw-ticket {
  animation: cw-drop 0.7s ease both;
}
.cw-note {
  animation: cw-lyric 2.1s ease infinite;
}
.cw-spark {
  animation: cw-twinkle 1.7s ease-in-out infinite alternate;
}
.cw-appear {
  animation: cw-arrive 0.42s ease;
}
@keyframes cw-wind {
  to {
    transform: rotate(360deg);
  }
}
@keyframes cw-arrive {
  from {
    opacity: 0;
    transform: scale(0.8) translateY(-8px);
  }
}
@keyframes cw-drop {
  from {
    opacity: 0.2;
    transform: translate(-61px, -52px) rotate(-22deg);
  }
}
@keyframes cw-lyric {
  0% {
    opacity: 0;
    transform: translateY(17px);
  }
  40% {
    opacity: 1;
  }
  100% {
    opacity: 0;
    transform: translate(-3px, -15px);
  }
}
@keyframes cw-twinkle {
  0% {
    opacity: 0.25;
    transform: scale(0.5);
  }
  100% {
    opacity: 1;
    transform: scale(1.15);
  }
}
@media (prefers-reduced-motion: reduce) {
  .cw-scene * {
    animation: none !important;
  }
}
</style>
