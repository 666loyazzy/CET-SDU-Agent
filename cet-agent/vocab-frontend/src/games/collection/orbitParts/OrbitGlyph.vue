<script setup lang="ts">
import { computed } from 'vue'
import { clockMinutes, stampValues, roomWindows } from './coordinates'

const props = defineProps<{ index: number; item: number; lit?: boolean }>()
const tint = computed(() => ['#73e1fa', '#ffac7a', '#d7acff', '#9be6ba', '#ff90a6'][props.item])
const gold = computed(() => props.item === 0 || props.item === 3)
const band = computed(() => (props.item < 2 ? '#3374e5' : '#f16c29'))
const minute = computed(() => clockMinutes[props.item])
const stamp = computed(() => stampValues[props.item])
</script>
<template>
  <svg
    viewBox="0 0 84 68"
    aria-hidden="true"
    fill="none"
    stroke-linejoin="round"
    stroke-linecap="round"
    class="orb-glyph"
  >
    <g v-if="index === 0" stroke="#201c48" stroke-width="2">
      <path d="M14 24 52 16 70 25 68 54 32 62 15 54Z" fill="#f5cec3" />
      <path d="M32 34 70 25 68 54 32 62Z" fill="#fff1d5" />
      <path d="M16 39 32 46 68 38" stroke="#e9a67c" stroke-width="4" />
      <path d="M21 26 24 57 M51 24 51 57" :stroke="band" stroke-width="7" />
      <path d="M11 23 52 14 73 23 31 33Z" :fill="gold ? '#ffed91' : '#eff8ff'" />
      <path d="M11 23 31 33 73 23 73 31 31 41 11 31Z" :fill="gold ? '#ffbe32' : '#a6bdd6'" />
      <path
        d="M22 20 50 28 50 36 M63 19 22 28 22 36"
        :stroke="band"
        stroke-width="8"
        stroke-linecap="butt"
      />
      <path
        d="M41 20Q23 22 25 11Q30 3 41 20 Q53 0 60 10Q62 19 41 20Z"
        :stroke="band"
        stroke-width="5"
      />
      <path d="m58 44 7-2v7l-7 2z" fill="#ff896e" stroke="#f5ceb3" stroke-width="1" />
    </g>
    <g v-else-if="index === 1">
      <path
        d="M10 47 Q5 30 42 28 T74 46"
        stroke="#88b2f0"
        stroke-width="2"
        stroke-dasharray="2 4"
      />
      <circle cx="42" cy="32" r="23" :fill="tint" stroke="#e8fbff" stroke-width="1.5" />
      <path d="M22 20Q21 53 56 50Q34 64 21 43Q16 30 22 20" fill="#63549d" opacity=".45" />
      <path d="M11 47 Q29 64 66 51 Q81 45 73 39" stroke="#bdcbfa" stroke-width="2.5" />
      <g fill="#304575" stroke="#304575" stroke-width="2">
        <path v-if="item === 0" d="M32 40a7 7 0 0 1 1-14 9 9 0 0 1 18-1 7.5 7.5 0 0 1 0 15Z" />
        <g v-else-if="item === 1" stroke-width="3.3" fill="none">
          <circle cx="37" cy="32" r="2" />
          <path d="M42 24q7 8 0 16 M47 18q14 14 0 28" />
        </g>
        <path
          v-else-if="item === 2"
          d="M42 44V31Q28 32 28 20Q44 17 42 33Q42 22 55 23Q55 35 42 35"
        />
        <path v-else d="M32 37Q35 34 35 28A7 7 0 1 1 49 28Q49 34 52 37ZM40 41h4" />
      </g>
      <circle :cx="lit ? 18 : 68" :cy="lit ? 52 : 50" r="3.5" fill="#ffda84" />
    </g>
    <g v-else-if="index === 2" stroke="#22204a" stroke-width="1.8">
      <path d="M18 63Q19 48 42 48T66 63Z" :fill="tint" />
      <path d="m30 50 12 11 12-11" fill="#fff2dc" />
      <rect x="16" y="16" width="52" height="39" rx="17" fill="#a2b9e8" />
      <rect x="21" y="20" width="42" height="33" rx="14" fill="#2a2756" />
      <path
        d="M26 30Q26 19 42 19T58 30V39Q58 51 42 51T26 39Z"
        :fill="['#ffc19c', '#a96655', '#f6b990', '#bf7a55'][item]"
      />
      <path d="M32 34v3m18-3v3m-11 5q3 3 6 0" stroke-width="2.5" />
      <path v-if="item === 0" d="M27 28V20Q14 10 31 10Q41-2 51 10Q69 10 58 21V28Z" fill="#fff7ed" />
      <g v-else-if="item === 1">
        <path d="M24 30Q17 8 40 8Q62 3 60 35Q51 30 46 21Q34 29 24 30Z" fill="#523256" />
        <path d="M45 8h10m-5-5v10" stroke="#ffd779" />
      </g>
      <g v-else-if="item === 2">
        <path d="M27 27Q12 20 30 12Q62 2 64 22L58 27Z" fill="#fa8274" />
        <path d="m43 10 1-5" stroke="#ffcf97" stroke-width="4" />
        <circle cx="52" cy="42" r="2.5" fill="#e15d73" stroke="none" />
      </g>
      <path v-else d="M24 27V15Q12 5 42 6Q72 5 60 15V27Z" fill="#535e9f" />
      <path
        v-if="item === 3"
        d="M24 24H60L53 28H30ZM37 16H47M42 14v5"
        stroke="#ffda79"
        fill="#ffda79"
      />
      <rect x="12" y="31" width="9" height="12" rx="3" :fill="tint" />
      <rect x="63" y="31" width="9" height="12" rx="3" :fill="tint" />
      <path d="M68 39Q67 48 54 47" stroke="#c1e8fc" />
      <rect x="49" y="45" width="7" height="4" rx="2" :fill="lit ? '#6dfbd0' : '#a8b3db'" />
    </g>
    <g v-else-if="index === 3">
      <circle cx="42" cy="34" r="28" fill="#272752" :stroke="tint" stroke-width="3" />
      <circle cx="42" cy="34" r="23" fill="#f7f3e5" />
      <path
        v-for="n in 12"
        :key="n"
        d="M42 13v3"
        :transform="'rotate(' + n * 30 + ' 42 34)'"
        stroke="#5c5d84"
        stroke-width="1.5"
      />
      <path
        d="M42 34V21"
        :transform="'rotate(' + (240 + minute / 2) + ' 42 34)'"
        stroke="#2c315b"
        stroke-width="4"
      />
      <path
        d="M42 34V17"
        :transform="'rotate(' + minute * 6 + ' 42 34)'"
        stroke="#ed6850"
        stroke-width="2.8"
      />
      <circle cx="42" cy="34" r="3" fill="#2c315b" />
    </g>
    <g v-else-if="index === 4" stroke="#1c1d48" stroke-width="2">
      <g v-if="item === 0">
        <path d="M19 56h46V23H19Z" fill="#ffd097" />
        <path d="M12 27 42 7 72 27Z" fill="#ed6d62" />
        <rect x="25" y="33" width="34" height="18" fill="#403058" />
        <rect x="29" y="38" width="26" height="10" rx="5" fill="#ffc464" />
        <path d="m36 39 2 3m6-3 2 3" stroke="#9f6144" />
      </g>
      <g v-else-if="item === 1" stroke="#b7ecff">
        <path d="M16 52V30L42 8 68 30V52Z" fill="#3989b7" />
        <path d="M29 52V29L42 8 55 29V52M16 30H68M42 8V52M16 43H68" />
        <path d="M11 55H73" stroke-width="5" />
        <path d="M22 35l-4 4m47-6-5 6M38 24l4-4" stroke="#fff" />
      </g>
      <g v-else-if="item === 2">
        <rect x="21" y="9" width="42" height="27" rx="3" fill="#faefd2" />
        <path d="M21 10 42 27 63 10" stroke="#df8069" />
        <path d="M13 34H71V56H13Z" fill="#d46859" />
        <path d="M10 33H74" stroke="#ffd37c" stroke-width="5" />
        <path d="M34 44h16" stroke="#733645" stroke-width="4" />
      </g>
      <g v-else>
        <path d="M21 45 16 30H65L61 45Z" fill="#fca76d" />
        <path d="M65 31 70 19 76 19" stroke="#ffc78a" stroke-width="4" />
        <g v-for="(color, i) in ['#fa7984', '#ffd061', '#b7a7ff']" :key="i">
          <circle :cx="28 + i * 15" :cy="i === 1 ? 15 : 22" r="9" :fill="color" />
          <circle :cx="28 + i * 15" :cy="i === 1 ? 15 : 22" r="2.5" fill="#fff7d0" stroke="none" />
        </g>
        <circle
          v-for="x in [27, 55]"
          :key="x"
          :cx="x"
          cy="51"
          r="7"
          stroke="#dec5af"
          fill="#302d52"
        />
      </g>
      <path d="M10 59H74" stroke="#d5e5ff" />
    </g>
    <g v-else-if="index === 5">
      <rect x="20" y="5" width="44" height="58" rx="5" :fill="tint" stroke="#ffeac6" />
      <rect x="24" y="10" width="36" height="36" rx="4" fill="#26335e" />
      <path
        v-if="item === 0"
        d="M33 35a6 6 0 0 1 1-12 8 8 0 0 1 16 0 6 6 0 0 1 0 12Z"
        :fill="tint"
      />
      <g v-else-if="item === 1" :stroke="tint" stroke-width="4">
        <circle cx="48" cy="22" r="6" />
        <path d="M43 26 32 37M36 33l3 3" />
      </g>
      <path v-else-if="item === 2" d="M29 28 42 16 55 28H52V39H45V31H39V39H32V28Z" :fill="tint" />
      <g v-else>
        <path d="M33 36Q27 21 53 16Q52 40 33 36" :fill="tint" />
        <path d="M30 39 46 23" stroke="#488672" stroke-width="2" />
      </g>
      <path d="M27 54h7m4 0h3m5 0h1m4 0h5" stroke="#4d4b79" stroke-width="3" />
    </g>
    <g v-else-if="index === 6">
      <rect
        x="8"
        y="10"
        width="68"
        height="48"
        rx="5"
        :fill="tint"
        stroke="#cfd9ef"
        stroke-width="2"
      />
      <rect x="13" y="14" width="58" height="29" rx="3" fill="#232855" />
      <path d="M18 48H66L69 56H15Z" fill="#253361" />
      <circle
        v-for="x in [26, 58]"
        :key="x"
        :cx="x"
        cy="29"
        r="9"
        :stroke="tint"
        stroke-dasharray="2 4"
        stroke-width="5"
        fill="#f6e7cb"
      />
      <path d="M37 28h10" stroke-width="4" stroke="#748aba" />
      <circle v-for="x in [23, 61]" :key="x" :cx="x" cy="52" r="2" fill="#d7e7f5" />
      <path :d="item < 2 ? 'M31 52h1m2 0h4' : 'M31 52h8'" stroke="#ffbf84" stroke-width="2" />
      <path :d="item % 2 ? 'M45 52h8' : 'M45 52h1m3 0h3'" stroke="#98e6db" stroke-width="2" />
    </g>
    <g v-else-if="index === 7">
      <rect
        x="11"
        y="11"
        width="62"
        height="46"
        rx="3"
        fill="#f9ecd0"
        stroke="#253456"
        stroke-width="5"
        stroke-dasharray="1 5"
      />
      <path d="M17 17H67V51H17Z" :fill="tint" />
      <path d="M19 19H65V49H19Z" stroke="#263863" stroke-opacity=".45" />
      <path v-if="item < 2" d="M38 23a11 11 0 1 0 5 19q-16 2-5-19" fill="#323970" />
      <g v-else-if="item === 2" stroke="#364471" stroke-width="2">
        <circle cx="29" cy="39" r="5" fill="#fff0ca" />
        <path d="m24 34 13-12m-3 22 10-12m-11 3 10-10" />
      </g>
      <g v-else-if="item === 3" stroke="#334377" stroke-width="2">
        <circle cx="34" cy="34" r="6" fill="#fce791" />
        <path v-for="n in 8" :key="n" d="M34 22v3" :transform="'rotate(' + 45 * n + ' 34 34)'" />
      </g>
      <g v-else fill="#394579">
        <circle cx="30" cy="29" r="6" />
        <circle cx="38" cy="32" r="6" />
        <circle cx="32" cy="38" r="6" />
        <path d="M27 41 44 25" stroke="#ffe5b1" stroke-width="2" />
      </g>
      <text x="54" y="42" text-anchor="middle" fill="#283056" font-size="22" font-weight="800">
        {{ stamp }}
      </text>
    </g>
    <g v-else-if="index === 8">
      <path d="M10 59H74M42 10V4" stroke="#bfd8f9" stroke-width="2" />
      <rect
        x="16"
        y="11"
        width="52"
        height="46"
        rx="8"
        fill="#7e8fbc"
        stroke="#ceddf5"
        stroke-width="2"
      />
      <rect
        v-for="n in 4"
        :key="n"
        :x="((n - 1) % 2) * 22 + 21"
        :y="n <= 2 ? 17 : 36"
        width="20"
        height="15"
        rx="3"
        :fill="item === roomWindows[n - 1] ? '#ffcd6d' : '#273259'"
      />
      <text
        v-for="(direction, i) in ['W', 'E']"
        :key="i"
        :x="i ? 53 : 31"
        y="9"
        font-size="9"
        font-weight="800"
        text-anchor="middle"
        fill="#f4f7ff"
      >
        {{ direction }}
      </text>
    </g>
    <g v-else>
      <circle cx="42" cy="34" r="28" fill="#24355c" :stroke="tint" stroke-width="2" />
      <circle cx="42" cy="34" r="23" :stroke="tint" stroke-opacity=".42" />
      <g v-if="item === 0" :stroke="tint" stroke-width="3.2">
        <rect x="36" y="18" width="12" height="20" rx="6" :fill="tint" />
        <path d="M31 33c0 14 22 14 22 0M42 44v6m-5 0h10" />
      </g>
      <path
        v-else-if="item === 1"
        d="M35 41V24L52 20V38M35 29 52 25"
        stroke-width="3"
        :stroke="tint"
      />
      <g v-if="item === 1" :fill="tint">
        <ellipse cx="31" cy="42" rx="6" ry="5" />
        <ellipse cx="48" cy="39" rx="6" ry="5" />
      </g>
      <path
        v-else-if="item === 2"
        d="M29 43Q33 38 33 30A9 9 0 1 1 51 30Q51 38 55 43ZM40 48h4"
        :stroke="tint"
        stroke-width="3"
        :fill="tint"
      />
      <path
        v-else-if="item === 3"
        d="M33 34a6 6 0 0 1 0-12 9 9 0 0 1 17 1 6 6 0 0 1 0 11Z M36 39l-3 5m11-5-3 5m11-5-3 5"
        :stroke="tint"
        :fill="tint"
        stroke-width="3"
      />
    </g>
  </svg>
</template>
