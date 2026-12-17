<script setup lang="ts">
import { computed } from 'vue'

// Camera negatives, the projection screen and the work print share these drawings.
// A shot of -1 is the leader shown before the editor makes a selection.
const props = defineProps<{ chapter: number; shot: number; active?: boolean }>()
const round = computed(() => props.shot === 1 || props.shot === 2)
const painted = computed(() => props.shot === 0 || props.shot === 2)
const winding = computed(() => props.shot === 0 || props.shot === 2)
</script>

<template>
  <svg
    class="cin-frame"
    :class="{ 'cin-active': active }"
    viewBox="0 0 120 64"
    preserveAspectRatio="xMidYMid meet"
    aria-hidden="true"
    fill="currentColor"
    stroke-linejoin="round"
    stroke-linecap="round"
  >
    <!-- A double rim, pressed star and a painted star on the original cans. -->
    <g v-if="chapter === 0 && shot >= 0">
      <ellipse cx="60" cy="55" rx="36" ry="5" opacity=".24" />
      <rect x="31" y="10" width="58" height="48" :rx="round ? 26 : 6" />
      <rect
        x="31"
        y="6"
        width="58"
        height="46"
        :rx="round ? 26 : 6"
        fill="#917770"
        stroke="currentColor"
        stroke-width="2"
      />
      <circle cx="60" cy="29" r="20" fill="#443247" stroke="#d7b497" stroke-width="2" />
      <g fill="#e9cda6">
        <circle
          v-for="i in 6"
          :key="i"
          :transform="'rotate(' + 60 * i + ' 60 29)'"
          cx="60"
          cy="16"
          r="4"
        />
        <circle cx="60" cy="29" r="3" />
      </g>
      <g class="cin-lid">
        <rect
          x="31"
          y="7"
          width="58"
          height="46"
          :rx="round ? 26 : 6"
          fill="#745f61"
          stroke="currentColor"
          stroke-width="1.5"
        />
        <rect
          x="31"
          y="4"
          width="58"
          height="46"
          :rx="round ? 26 : 6"
          fill="#b19a89"
          stroke="#463b49"
          stroke-width="1.5"
        />
        <rect
          x="34"
          y="7"
          width="52"
          height="40"
          :rx="round ? 23 : 4"
          fill="#847275"
          stroke="#fbe4bb"
          stroke-width="1"
        />
        <path
          d="M39 25 Q41 12 57 10 M83 28 Q80 41 68 44"
          stroke="#ead5ba"
          opacity=".5"
          fill="none"
        />
        <path
          d="m60 12 4 10 12 1-9 8 2 10-9-6-10 6 3-11-9-7 12-1z"
          :fill="painted ? '#fff5d1' : 'none'"
          :stroke="painted ? '#fff5d1' : '#3d2e42'"
          stroke-width="2"
        />
        <path
          v-if="!painted"
          d="m60 15 3 9 10 0 M46 24 l9 6 -2 7 M55 36 l5-3 7 4"
          fill="none"
          stroke="#ecd0ac"
        />
      </g>
    </g>

    <!-- The splices. The wind always moves from left to right. -->
    <g v-else-if="chapter === 1 && shot >= 0">
      <circle cx="96" cy="15" r="11" opacity=".17" />
      <path opacity=".19" d="M0 47 18 34 39 48 68 31 93 45 110 37 120 40V64H0Z" />
      <path d="M0 56Q23 46 58 54T120 49V64H0Z" opacity=".34" />
      <g fill="none" stroke="currentColor" stroke-width="1.5" opacity=".7" class="cin-breeze">
        <path d="M4 15h20c11 0 8-9 3-7M0 19h17m65 18h22c7 0 7 6 3 6m-10-10h22" />
      </g>
      <g v-if="shot === 0">
        <path d="M20 56 22 6M101 55 99 6" stroke="currentColor" stroke-width="4" />
        <path d="M13 9Q61 17 108 9" fill="none" stroke="currentColor" stroke-width="1.5" />
        <g class="cin-sway">
          <path
            d="M34 12Q48 16 79 12C96 22 101 42 79 51Q65 45 40 50Q52 36 34 12Z"
            fill="#fff2d0"
            stroke="currentColor"
            stroke-width="1.8"
          />
          <path d="M40 15Q65 29 43 49Q54 25 40 15M78 13Q103 36 75 47Q94 37 78 13" opacity=".3" />
        </g>
        <path d="M39 10v8M74 10v8" stroke="currentColor" stroke-width="3" />
      </g>
      <g v-else-if="shot === 1" class="cin-drift">
        <g transform="rotate(-22 60 32)">
          <ellipse cx="60" cy="37" rx="38" ry="9" />
          <path
            d="M39 33Q37 10 58 10T81 33Z"
            fill="#c39368"
            stroke="currentColor"
            stroke-width="2"
          />
          <path d="M40 24Q59 31 80 24L81 33Q60 41 39 33Z" />
          <path d="M45 31C31 30 39 55 14 43Q28 61 45 31" />
        </g>
      </g>
      <g v-else-if="shot === 2">
        <path d="M0 44Q27 17 62 26Q37 18 0 35M15 31Q16 16 42 8Q10 15 9 34" />
        <g class="cin-sway">
          <path
            d="M20 24Q14 4 34 4Q39 17 20 24M36 13Q46 0 60 8Q54 17 36 13M38 25Q47 9 65 18Q55 30 38 25M28 28Q54 25 50 45Q34 46 28 28"
          />
        </g>
        <g class="cin-drift">
          <path
            d="M68 31Q62 13 83 16Q85 27 68 31M72 39Q93 29 97 45Q80 51 72 39M94 19Q94 5 112 10Q110 20 94 19"
          />
        </g>
      </g>
      <g v-else>
        <path d="M24 4H96V61H24ZM30 10V55H90V10Z" fill-rule="evenodd" />
        <path d="M60 5v51M28 32H95" fill="none" stroke="currentColor" stroke-width="3" />
        <g class="cin-sway" fill="#ffefce" stroke="currentColor" stroke-width="1.6">
          <path
            d="M23 5H50C47 41 73 34 66 52C54 48 43 55 34 54Q19 33 23 5ZM79 5H97C89 23 118 29 114 46L91 52Q80 36 79 5Z"
          />
          <path d="M32 10Q32 40 46 46M88 9Q86 32 100 42" fill="none" opacity=".45" />
        </g>
      </g>
    </g>

    <!-- The close-up distinguishes costume, motion and the knot independently. -->
    <g v-else-if="chapter === 2 && shot >= 0">
      <path d="M52 27 119 11" fill="none" stroke="currentColor" stroke-width="2" />
      <g v-if="shot !== 1">
        <circle cx="86" cy="19" r="3.5" />
        <path d="M86 18 79 12M86 19l7 5" stroke="currentColor" stroke-width="2.7" />
      </g>
      <g transform="rotate(14 48 32)" stroke="currentColor" stroke-width="1.8">
        <path d="M15 44Q24 27 38 26L52 24L59 38Q51 51 26 58Z" fill="#da9e75" />
        <rect x="39" y="13" width="21" height="33" rx="3" fill="#fff1c6" />
        <path d="M40 23H59M41 27H59M41 31H59M41 35H59M40 39H59" />
        <rect x="34" y="11" width="31" height="7" rx="3" />
        <rect x="34" y="43" width="31" height="7" rx="3" />
        <path
          d="M29 37C29 32 42 22 48 25Q52 27 40 36M61 30Q70 31 60 36Q69 38 58 42"
          fill="#da9e75"
        />
      </g>
      <path
        d="M-1 40 23 34 33 58 20 64H-1Z"
        fill="#fff8df"
        stroke="currentColor"
        stroke-width="1.6"
      />
      <path
        v-if="shot !== 2 && shot !== 4"
        d="M4 40 12 62M13 37 22 60M21 36 30 57"
        stroke="currentColor"
        stroke-width="4"
      />
      <path
        d="M78 43h29m-8-8 8 8-8 8"
        :transform="winding ? 'rotate(180 92.5 43)' : undefined"
        fill="none"
        stroke="currentColor"
        stroke-width="3.8"
      />
    </g>

    <!-- Title and action frames are interleaved by the editor. -->
    <g v-else-if="chapter === 3 && (shot === 3 || shot < 0)">
      <path fill="#302337" d="M0 0h120v64H0z" />
      <g fill="none" stroke="#ffeac0" stroke-width=".7">
        <path d="M11 4H109Q109 11 116 11V53Q109 53 109 60H11Q11 53 4 53V11Q11 11 11 4Z" />
        <path d="M8 21v-6q7-1 7-7h27M78 8h27q0 6 7 7v6M8 43v6q7 1 7 7h27M78 56h27q0-6 7-7v-6" />
        <path d="M38 15q17 1 22-6 5 7 22 6M38 49q17-1 22 6 5-7 22-6" />
      </g>
      <text
        x="60"
        y="38"
        font-size="17"
        letter-spacing="2"
        text-anchor="middle"
        fill="#ffecc8"
        font-family="var(--cet-serif, serif)"
      >
        借一阵风
      </text>
    </g>
    <g v-else-if="chapter === 3 && shot < 2">
      <path
        d="M0 36 30 33L49 22Q54 20 55 23L51 28 64 28Q70 29 63 33L46 42 0 55Z"
        stroke="currentColor"
        stroke-width="1.8"
        fill="#e8b98d"
      />
      <path d="M0 32 27 29 33 51 0 60Z" />
      <path d="M57 61Q63 54 60 28T72 0" fill="none" stroke="currentColor" stroke-width="1.4" />
      <circle cx="60" cy="26" r="3" />
      <g v-if="shot === 1">
        <path
          d="M120 26 90 19Q67 14 60 19L55 23Q54 28 62 24L72 26 67 29Q64 34 72 33L91 34 120 46Z"
          fill="#e8b98d"
          stroke="currentColor"
          stroke-width="1.8"
        />
        <path d="M120 21 94 15 87 37 120 51Z" />
      </g>
    </g>

    <!-- The paper puppets cast solid shadows, each on a stick. -->
    <g v-else-if="chapter === 4 && shot >= 0">
      <path d="M59 64V29" fill="none" stroke="currentColor" stroke-width="2.5" />
      <g v-if="shot === 0" class="cin-wave">
        <path
          d="M55 57Q55 47 47 40L35 30C31 25 35 23 39 25L47 30 39 14C37 10 42 8 44 12L53 25 49 7C49 3 54 2 55 6L60 23 61 6C62 2 67 3 67 8L66 25 72 13Q78 8 77 16L74 32Q74 39 68 46V57Z"
        />
      </g>
      <path
        v-else-if="shot === 1"
        d="M54 59 58 37 46 29Q26 44 23 28Q13 15 38 13Q42 3 55 7Q73-3 80 12Q98 8 97 22Q101 36 85 32Q74 37 73 30L61 38 67 59ZM49 27 58 33V24Q53 24 49 27M61 26V34L70 27Q63 25 61 26"
        fill-rule="evenodd"
      />
      <path
        v-else-if="shot === 2"
        class="cin-drift"
        d="M31 45C9 44 13 22 31 25Q35 14 47 19C52 1 76 6 77 20Q92 15 94 28C112 31 104 45 96 45Z"
      />
      <path
        v-else
        class="cin-drift"
        d="M9 29 39 33Q32 25 34 10L46 22Q45 5 58 2Q62 18 77 24Q84 13 92 22L105 26 93 28Q81 44 65 43Q55 58 35 59L50 43 33 41 11 46 20 38Z"
      />
    </g>
    <!-- Live cues at the piano. -->
    <g v-else-if="chapter === 5 && shot === 0">
      <path
        d="M25 11q-9 9 0 18M95 11q9 9 0 18M17 5Q3 18 17 34M103 5q14 13 0 29"
        fill="none"
        stroke="currentColor"
        stroke-width="2"
        opacity=".62"
      />
      <g class="cin-wave">
        <circle cx="60" cy="8" r="5" />
        <circle cx="60" cy="52" r="6" />
        <path
          d="M31 49C51 36 30 11 60 8C90 11 69 36 89 49Z"
          fill="#c99350"
          stroke="currentColor"
          stroke-width="2"
        />
        <path d="M45 36Q45 21 52 17" stroke="#ffe7ae" stroke-width="4" fill="none" />
        <rect x="30" y="47" width="60" height="5" rx="2" />
      </g>
    </g>
    <g v-else-if="chapter === 5 && shot === 1">
      <rect x="9" y="23" width="102" height="36" rx="3" />
      <rect
        v-for="i in 9"
        :key="i"
        :x="i * 11 + 1"
        y="26"
        width="9"
        height="30"
        rx="1"
        :fill="i === 5 ? '#eda85e' : '#ffefc8'"
      />
      <rect
        v-for="i in [1, 2, 4, 5, 6, 8]"
        :key="i"
        :x="i * 11 + 8"
        y="25"
        width="6"
        height="18"
        rx="1"
      />
      <path class="cin-drift" d="M52 17a5 3 0 1 1-2-3V4L69 1V14a5 3 0 1 1-2-3V6L52 9Z" />
    </g>
    <g v-else-if="chapter === 5 && shot === 3">
      <path d="M17 61Q74 59 65 28" fill="none" stroke="currentColor" stroke-width="1.3" />
      <g class="cin-drift">
        <path
          d="m45 14 33-10 10 27-39 20Z"
          fill="#c64838"
          stroke="currentColor"
          stroke-width="1.5"
        />
        <path d="M45 14 88 31 78 4 49 51Z" fill="#ff9d59" />
        <path d="M49 51Q40 49 35 41L38 54 43 52 43 60 52 56Z" />
      </g>
    </g>

    <!-- Leader, shadow stage and original actress. -->
    <g v-else-if="chapter === 0">
      <g stroke="currentColor" fill="none" opacity=".6">
        <circle cx="60" cy="32" r="28" />
        <circle cx="60" cy="32" r="25" />
        <path d="M0 32h120M60 0v64" stroke-width=".6" />
      </g>
      <path d="M60 0V32L117 0Z" opacity=".17" class="cin-sweep" />
      <text
        text-anchor="middle"
        x="60"
        y="46"
        font-family="Georgia, serif"
        font-weight="bold"
        font-size="42"
      >
        5
      </text>
    </g>
    <g v-else-if="chapter === 4">
      <path d="M0 0H120V64H94Q89 50 104 35Q83 27 71 5Q60 11 47 5Q39 22 15 35Q25 46 28 64H0Z" />
      <path
        d="M3 31Q25 25 34 6M4 56 9 38M117 31Q95 25 86 6M116 56 111 38"
        stroke="#ffc67b"
        opacity=".5"
        stroke-width="1.5"
        fill="none"
      />
      <path d="M60 19 63 29 73 32 63 35 60 45 57 35 47 32 57 29Z" />
    </g>
    <g v-else>
      <circle cx="62" cy="28" r="23" opacity=".14" />
      <path
        d="M0 59Q28 52 62 59Q95 62 120 52V64H0ZM0 39Q24 35 38 57Q23 37 0 46M120 43Q98 44 80 61Q97 39 120 35"
        opacity=".44"
      />
      <g v-if="chapter === 2">
        <path d="M0 14Q36 8 47 28T120 33" stroke="currentColor" stroke-width="1.5" fill="none" />
        <g transform="rotate(-19 60 32)">
          <path d="M42 7H78V15H73V49H78V57H42V49H47V15H42Z" />
          <path
            v-for="i in 7"
            :key="i"
            :d="'M47 ' + (13 + i * 4) + 'l26 2'"
            stroke="#ffd69a"
            stroke-width="1.4"
          />
        </g>
      </g>
      <g v-else>
        <path d="M56 43 55 54 49 63H54L60 55 61 43 64 55 65 64H70L69 54 68 42Z" />
        <g :transform="chapter === 3 ? 'rotate(43 61 42)' : undefined">
          <path
            d="M55 21Q45 20 50 12Q48 3 60 3Q72 2 70 14L73 17 69 18Q69 24 63 22L63 26Q67 29 67 35Q73 40 77 48Q61 52 38 46Q51 40 53 31Q55 25 58 24Z"
          />
          <path d="M54 12Q45 3 40 12Q38 22 25 18Q39 28 45 19Q49 14 54 17Z" class="cin-breeze" />
          <path
            v-if="chapter === 5 && shot === 2"
            class="cin-wave"
            d="m65 28 12 3 9-18-1-6 3 4 5-6-1 10-12 22-16-4Z"
          />
          <path v-else d="M65 26 75 35 82 32 84 34 74 41 62 32Z" />
          <path d="M55 24Q40 32 32 26Q49 29 55 22" fill="#aa554c" />
        </g>
      </g>
    </g>
  </svg>
</template>

<style scoped>
.cin-frame {
  display: block;
  color: #3c2a3f;
  width: 100%;
  height: 100%;
}
.cin-lid {
  transition: transform 0.4s ease;
}
.cin-active .cin-lid {
  transform: translate(21px, -1px) rotate(9deg);
  transform-origin: center;
}
.cin-active .cin-breeze {
  animation: cin-wind 2.3s ease-in-out infinite alternate;
}
.cin-active .cin-sway {
  transform-origin: 60px 10px;
  animation: cin-sway 2s ease-in-out infinite alternate;
}
.cin-active .cin-drift {
  animation: cin-drift 1.9s ease-in-out infinite alternate;
}
.cin-active .cin-wave {
  transform-box: fill-box;
  transform-origin: center;
  animation: cin-wave 1.15s ease-in-out infinite alternate;
}
.cin-sweep {
  transform-origin: center;
  animation: cin-turn 4.5s linear infinite;
}
@keyframes cin-turn {
  to {
    transform: rotate(360deg);
  }
}
@keyframes cin-wind {
  from {
    transform: translateX(-4px);
  }
  to {
    transform: translateX(4px);
  }
}
@keyframes cin-sway {
  from {
    transform: skewX(-4deg);
  }
  to {
    transform: skewX(6deg);
  }
}
@keyframes cin-drift {
  from {
    transform: translate(-3px, -1px);
  }
  to {
    transform: translate(4px, 2px);
  }
}
@keyframes cin-wave {
  from {
    transform: rotate(-12deg);
  }
  to {
    transform: rotate(12deg);
  }
}
@media (prefers-reduced-motion: reduce) {
  .cin-frame * {
    transition: none !important;
    animation: none !important;
  }
}
</style>
