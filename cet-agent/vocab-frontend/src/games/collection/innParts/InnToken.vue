<script setup lang="ts">
// Shared brushwork for the larger scene props, the objects on the desk and their miniatures.
defineProps<{ stage: number; item: number; active?: boolean; stamped?: boolean }>()
const inks = ['#eb9234', '#36a897', '#ce7439', '#38756c']
</script>
<template>
  <svg
    class="cloudinn-token"
    viewBox="0 0 96 80"
    aria-hidden="true"
    fill="none"
    stroke-linejoin="round"
    stroke-linecap="round"
  >
    <template v-if="stage === 0">
      <g transform="rotate(28 48 40)" stroke="#723d2f" stroke-width="2">
        <path d="M43 30h9v23h10v7h-6v5h6v6H43Z" fill="#e69541" />
        <path d="M46 31h3v37h-3zm6 24h7" stroke="#ffe9a9" stroke-width="2" />
        <path
          d="M45 37c-12-1-15-9-13-17c2-8 9-11 16-11s15 4 16 13c1 8-4 14-13 15Z"
          fill="#edac52"
        />
        <circle cx="48" cy="23" r="9" fill="#fff0ba" />
        <circle cx="48" cy="23" r="6" fill="#85523e" />
        <path d="M41 40h14M41 44h14" stroke-width="3" />
      </g>
      <path d="M56 22 Q72-2 77 26L72 43" stroke="#834739" stroke-width="3" />
      <path d="M56 22 Q72-2 77 26L72 43" stroke="#ffd684" stroke-width="1.2" />
      <path
        d="M68 28h10l11 10v27l-7 7H57l-7-7V38Z"
        :fill="['#a13b4c', '#426187', '#277571', '#703c69'][item]"
        stroke="#683839"
        stroke-width="2"
      />
      <path d="M68 31h9l9 9v23l-6 6H59l-6-6V40Z" stroke="#f5bf6b" stroke-width="1.3" />
      <circle cx="70" cy="36" r="2.5" fill="#ffd584" />
      <g fill="#ffedb6" stroke="#ffc872">
        <template v-if="item === 0">
          <path d="M65 62q-17-10-6-14q0-6 6-4q4-7 9 0q6-2 6 4q10 4-6 14Z" />
          <path
            d="m61 49 7 11m-2-14 3 13m4-13-2 13m7-10-6 11"
            stroke="#b84c53"
            stroke-width="1.5"
          />
        </template>
        <template v-if="item === 1">
          <path d="M61 59C57 50 69 41 81 41l-3 9-5 2 3 1q-4 7-15 6Z" />
          <path d="M58 64 74 48" stroke="#ffc872" stroke-width="2.5" />
          <path d="m63 58 12-11" stroke="#556887" />
        </template>
        <path v-if="item === 2" d="m70 41 7 9h-4l6 7h-4l5 5H59l6-5h-4l6-7h-4Z M69 62h2v3h-2Z" />
        <path v-if="item === 3" d="M70 41l3 8 9 1-7 6 2 8-7-4-8 4 2-8-7-6 9-1Z" />
      </g>
    </template>
    <g v-else-if="stage === 1" stroke="#61363a" stroke-width="2.4">
      <template v-if="item === 0">
        <path d="M41 33Q55 30 55 14L65 24Q70 36 60 45l15 13-9 12-27-19-8 19-14-6Z" fill="#a44350" />
        <path d="M29 26q-6-14 14-15q26-4 28 14q5 16-16 19q-25 6-34-4q-7-8 8-14Z" fill="#ed6a59" />
        <path
          d="M27 27q10 8 29 6t14-12M43 46l-9 11M64 57l-6 6M26 65l-4 5m10-2-3 5m42-8 4 3m-8 1 5 4"
          stroke="#fbb261"
          stroke-width="3"
        />
        <path d="M34 21q9-7 24-1q-14 7-24 1Z" fill="#863548" />
        <path d="M25 35q11 8 29 5m-27 8 10 5m16 4 7-9" stroke="#faaf8a" stroke-width="2" />
      </template>
      <template v-else-if="item === 1">
        <path d="M64 34C90 12 89 61 62 55" stroke-width="10" />
        <path d="M64 34C90 12 89 61 62 55" stroke="#e6ad5e" stroke-width="5" />
        <path d="M33 28Q36 25 34 22H24Q10 22 12 10H6q-2 25 19 33L31 55Z" fill="#66a9a3" />
        <path d="M31 26H61C82 42 70 65 50 65C24 68 13 43 31 26Z" fill="#5bb2ae" />
        <path d="M25 48q24 9 44-2q-9 25-29 18Q27 61 25 48Z" fill="#347584" stroke="none" />
        <path d="m26 43 9 5 9-6 9 5 11-6" stroke="#f6ce83" stroke-width="3" />
        <path d="M28 27q2-10 17-10q13 0 19 10Z" fill="#f5b359" />
        <circle cx="46" cy="14" r="4" fill="#ed8e4f" />
        <path d="M32 36q-3 2-2 5M12 21q2 7 7 8" stroke="#c3f4dc" stroke-width="3" />
        <path d="M9 6q8-5 13 1t11 1" stroke="#fff2c2" stroke-width="3" />
        <path d="M35 62h24l3 6H31Z" fill="#dc873a" />
      </template>
      <template v-else-if="item === 2">
        <path d="M36 23V16a12 11 0 0 1 24 0v7" stroke-width="4" />
        <path d="M30 29h36l-3 30H33Z" fill="#ffe091" />
        <path d="M37 29h20l-2 31H40Z" stroke-width="1.5" fill="#fff0c2" />
        <path d="M43 48q0-4 5-10q8 10 1 15q-8 0-6-5Z" fill="#f98541" stroke="#efa039" />
        <path d="M24 29l12-12h24l12 12ZM27 64l7-7h29l7 7v5H27Z" fill="#775357" />
        <path d="M32 25h33M34 64h29" stroke="#f9b457" stroke-width="3" />
        <path
          d="M23 34 18 32m4 11h-7m8 7-6 3m55-18 5-4m-5 12h9m-7 7 4 3"
          stroke="#fbd179"
          stroke-width="3"
        />
      </template>
      <template v-else>
        <ellipse cx="47" cy="62" rx="35" ry="7" fill="#9eafc9" />
        <ellipse cx="47" cy="58" rx="36" ry="8" fill="#fff1cf" />
        <path d="M64 34C88 15 90 52 62 51" stroke-width="10" />
        <path d="M64 34C88 15 90 52 62 51" stroke="#fff0c0" stroke-width="5" />
        <path d="M18 27h51q-2 33-24 33Q20 61 18 27Z" fill="#fff8d5" />
        <path d="M22 44q9 6 41 0q-7 14-19 14Q28 58 22 44Z" stroke="none" fill="#a7d0dd" />
        <ellipse cx="43.5" cy="27" rx="25.5" ry="7.5" fill="#ffd983" />
        <ellipse cx="43" cy="27" rx="20" ry="4" stroke="none" fill="#bd886e" />
        <path d="M33 38v8m-4-4h8" stroke="#f6a05b" />
        <path d="M15 13h12M21 7v12M58 10h7M61 7v6" stroke="#f8b551" stroke-width="3" />
      </template>
    </g>
    <g v-else-if="stage === 2" stroke="#643844" stroke-width="2">
      <g class="cloudinn-cork" :class="{ 'cloudinn-open': active }">
        <path d="M37 9H59L56 24H40Z" fill="#c8864d" />
        <path d="M40 12h16" stroke="#ffcb74" stroke-width="3" />
      </g>
      <path d="M37 17H59V30Q77 37 76 53Q76 74 48 74Q20 74 20 53Q19 37 37 30Z" fill="#fdf5de" />
      <path
        d="M26 45Q36 39 48 44T70 44Q80 69 48 70Q16 69 26 45Z"
        :fill="inks[item]"
        stroke="none"
      />
      <rect x="34" y="16" width="28" height="7" rx="3" fill="#ffc260" />
      <path d="M36 28H60" stroke-width="3" />
      <path d="M37 36Q29 40 27 48" stroke="#fff" stroke-width="4" />
      <circle cx="48" cy="51" r="14" fill="#fff0cb" stroke="#9e5d48" />
      <template v-if="item === 0">
        <circle cx="48" cy="51" r="9" fill="#ffb347" stroke="#e1722e" />
        <path d="M48 43v16m-7-12 14 8m-14 0 14-8" stroke="#ffe4a1" stroke-width="1.5" />
      </template>
      <template v-else-if="item === 1">
        <path
          d="M46 57Q40 44 57 42Q57 57 46 57ZM46 57Q37 56 38 48Q46 48 46 57Z"
          fill="#73b67d"
          stroke="#34765e"
        />
        <path d="m45 60 8-12" stroke="#376e56" stroke-width="1.5" />
      </template>
      <path
        v-else-if="item === 2"
        d="M41 58V51Q34 43 48 43Q62 43 55 51V58Z"
        fill="#ffcb74"
        stroke="#a05338"
        stroke-width="3"
      />
      <path v-else d="M48 41l7 9h-3l5 7H39l5-7h-3Zm0 16v4" fill="#377c74" stroke="#275f5a" />
    </g>
    <template v-else-if="stage === 3">
      <g stroke="#573546" stroke-width="2.2">
        <g v-if="!stamped">
          <path d="M40 11Q33 24 41 33L36 44H60L55 33Q63 24 56 11Z" fill="#98514a" />
          <ellipse cx="48" cy="14" rx="13" ry="9" fill="#a35e4d" />
          <rect x="27" y="39" width="42" height="17" rx="5" fill="#814342" />
          <path d="M27 47H69V57H27Z" fill="#e49945" />
        </g>
        <ellipse cx="48" cy="55" rx="29" ry="19" fill="#9f573b" />
        <ellipse
          cx="48"
          cy="53"
          rx="28"
          ry="18"
          :fill="!stamped ? '#f4c987' : [0, 3].includes(item) ? '#c9dfe9' : '#ffdc8a'"
        />
        <ellipse
          cx="48"
          cy="53"
          rx="23"
          ry="14"
          :fill="!stamped ? ([0, 3].includes(item) ? '#fdefbd' : '#523964') : 'none'"
          stroke="#824339"
          stroke-width="1.5"
        />
      </g>
      <!-- Before validation, show destinations only. The stamp code is a listening clue. -->
      <g v-if="!stamped">
        <circle v-if="[0, 3].includes(item)" cx="48" cy="48" r="5" fill="#e66a42" />
        <path v-else d="M50 42a6 6 0 1 0 5 9q-9 0-5-9Z" fill="#fff3ba" />
        <path
          v-if="[0, 2].includes(item)"
          d="M29 56 39 47 49 56 57 49 67 56Q47 69 29 56"
          fill="#33867e"
          stroke="#215358"
          stroke-width="1.5"
        />
        <path
          v-else
          d="M29 54q5-5 10 0t10 0 10 0 8 0m-32 5q4-4 9 0t10 0 7 0"
          stroke="#318da5"
          stroke-width="3"
        />
      </g>
      <g v-else-if="[0, 2].includes(item)">
        <path d="M37 60Q34 45 62 44Q58 62 37 60Z" fill="#27685f" />
        <path d="m36 61 19-11" stroke="#ffebc5" stroke-width="2" />
      </g>
      <g v-else>
        <path
          d="M43 62Q25 48 38 48Q39 44 44 45Q48 40 52 45Q57 44 58 48Q71 48 53 62Z"
          fill="#8f414a"
        />
        <path d="m40 50 6 9m2-12v12m8-9-6 9" stroke="#fff0c3" stroke-width="1.5" />
      </g>
    </template>
    <g
      v-else-if="item === 0 || item === 3"
      :fill="item === 0 ? '#edaf39' : '#398abc'"
      stroke="#55324b"
      stroke-width="2.4"
    >
      <path d="M31 7h25v38q0 7-8 11L21 73l3-15-11-4 17-12q6-6 1-35Z" />
      <path d="M31 7h25Q50 39 83 55l-12 1-1 14Q30 53 31 7Z" />
      <path d="M30 16H59V23H30ZM26 7H62V15H26Z" fill="#f3ba68" />
      <path d="M42 27q3 18 22 28M25 54l12-8" stroke="#fff2ad" stroke-width="3" />
    </g>
    <g v-else-if="item === 1" stroke="#733746" stroke-width="2.2">
      <path d="M35 43l6 25h14l7-25" fill="none" />
      <path d="M42 55Q14 34 26 16Q31 5 48 5T70 16Q82 34 54 55Z" fill="#eb6950" />
      <path d="M42 54Q17 13 48 5Q78 13 54 54Z" fill="#fff2b8" stroke-width="1.2" />
      <path d="M46 54Q36 13 48 5Q60 13 50 54Z" stroke="none" fill="#b93c4d" />
      <path d="m24 25 8 6 8-5 8 6 9-6 7 5 8-6" stroke="#f9bf55" stroke-width="3" />
      <path d="M39 63h18l-2 11H41Z" fill="#c27844" />
    </g>
    <template v-else>
      <g
        v-for="k in 2"
        :key="k"
        :transform="k === 1 ? 'translate(6 0) scale(.82)' : 'translate(26 27) scale(.74)'"
        stroke="#75414e"
        stroke-width="2.5"
      >
        <path d="M12 33 32 35 20 8 52 26 70 13 64 34 82 41 55 44 44 58 27 44Z" fill="#fff6cf" />
        <path d="M27 44 47 39 69 6 63 36 43 55Z" fill="#efbc89" />
        <path d="M43 55 28 44 37 43 12 33" fill="#cc6252" />
        <circle cx="61" cy="30" r="1.5" fill="#75414e" />
      </g>
    </template>
  </svg>
</template>
<style scoped>
.cloudinn-token {
  display: block;
  overflow: visible;
  pointer-events: none;
}
.cloudinn-cork {
  transform-origin: 46px 20px;
  transition: transform 0.28s ease;
}
.cloudinn-cork.cloudinn-open {
  transform: translate(11px, -6px) rotate(23deg);
}
@media (prefers-reduced-motion: reduce) {
  .cloudinn-cork {
    transition: none;
  }
}
</style>
