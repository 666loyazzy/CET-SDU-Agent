<script setup lang="ts">
// The perched bird faces left, feet at the local origin. Its markings are evidence.
defineProps<{ mark?: 'brow' | 'throat'; flying?: boolean; singing?: boolean }>()
</script>

<template>
  <g class="forest-bird" stroke-linecap="round" stroke-linejoin="round">
    <g v-if="flying">
      <path d="M-9 -13 Q-33 -62 -5 -85 L-1 -76 Q-3 -89 10 -98 Q10 -70 45 -20Z" fill="#1d4449" />
      <path d="M-5 -70 L12 -40 M5 -71 L26 -31" stroke="#568890" stroke-width="3" />
      <path d="M32 -6 L94 -17 L88 -7 L102 -4 L34 5Z" fill="#163844" />
      <path d="M-65 -8 Q-57 -34 -27 -23 Q-7 -35 51 -8 Q12 25 -44 8 Q-61 7 -65 -8Z" fill="#13777c" />
      <path d="M-56 1 Q-11 0 44 -4 Q-8 24 -50 6" fill="#ffdf98" />
      <path d="M-59 -16 L-81 -8 L-55 -6 M-63 -10 Q-45 -17 -24 -10 Q-42 7 -63 -10Z" fill="#143543" />
      <path
        v-if="mark === 'brow'"
        d="M-58 -15 Q-44 -23 -31 -15"
        fill="none"
        stroke="#ffffdf"
        stroke-width="4"
      />
      <path v-if="mark === 'throat'" d="M-60 -6 Q-49 3 -34 -4 Q-38 9 -53 5Z" fill="#fffef0" />
      <circle cx="-49" cy="-9" r="3" fill="#ffb457" />
      <circle cx="-49" cy="-9" r="1.8" fill="#0d202d" />
      <g class="forest-flight-wing">
        <path
          d="M-17 -10 Q-13 -53 83 -90 L73 -75 L96 -85 L75 -63 L90 -69 L68 -47 L80 -51 L56 -29 Q46 -15 17 0Z"
          fill="#173a4e"
        />
        <path d="M-15 -12 Q-5 -53 73 -86 L34 -43 L65 -58 Q40 -26 4 -11Z" fill="#258f97" />
        <path d="M-14 -15 Q10 -60 64 -80 Q41 -57 30 -54 Q9 -30 -14 -15Z" fill="#74cac0" />
        <path
          d="M42 -51 L75 -76 M36 -38 L71 -60 M26 -25 L65 -45 M21 -16 L54 -30"
          fill="none"
          stroke="#81ced0"
          stroke-width="2"
        />
        <path d="M-8 -15 Q14 -21 35 -41 Q24 -20 1 -9Z" fill="#ffefbb" />
      </g>
    </g>
    <g v-else>
      <g fill="none" stroke="#543d32" stroke-width="3">
        <path d="M-20 -29 L-18 -15 L-29 -3 L-35 1 M-29 -3 L-24 0 L-23 3 M-28 -4 L-17 0" />
        <path d="M8 -29 L11 -16 L0 -4 L-9 -1 L-10 2 M0 -4 L6 -1 L7 3 M-2 -3 L15 0" />
      </g>
      <path d="M2 -12 L8 -18 L15 -13 L9 -7Z" fill="#ffe289" stroke="#704b2d" stroke-width="1.4" />
      <path d="M4 -12 L9 -16" stroke="#fff7bd" stroke-width="1.8" />
      <path d="M28 -52 L119 -9 L114 -3 L124 2 L111 4 L44 -23Z" fill="#1b384b" />
      <path d="M39 -44 L108 -8 M40 -36 L98 -5" stroke="#6ca9ae" stroke-width="2" />
      <path d="M95 -19 L116 -8 L114 -4 L98 -11Z" fill="#fff0c8" />
      <path
        d="M-57 -79 Q-60 -115 -26 -110 Q-7 -108 6 -88 Q33 -74 61 -37 L78 -18 L49 -26 Q-37 6 -57 -79Z"
        fill="#f2b052"
      />
      <path
        d="M-43 -47 Q-8 -33 4 -54 Q31 -43 65 -26 Q59 -20 31 -19 Q-16 -8 -43 -47Z"
        fill="#fff0c2"
      />
      <path d="M-27 -28 Q5 -17 24 -31 L65 -24 Q8 -7 -27 -28Z" fill="#b7895a" />
      <path
        d="M-54 -87 Q-53 -115 -25 -111 Q-2 -108 8 -89 Q39 -71 70 -32 L8 -52 Q-23 -77 -54 -87Z"
        fill="#147c83"
      />
      <path d="M-53 -90 Q-48 -116 -18 -105 L-9 -96 Q-30 -105 -53 -90Z" fill="#6dd4be" />
      <path d="M-58 -85 Q-45 -96 -4 -84 L-18 -79 L-11 -77 Q-44 -54 -58 -85Z" fill="#123545" />
      <path
        v-if="mark === 'brow'"
        d="M-57 -90 Q-43 -104 -11 -89 Q-38 -94 -56 -85Z"
        fill="#ffffed"
      />
      <path
        v-if="mark === 'throat'"
        d="M-56 -79 Q-53 -64 -24 -70 Q-30 -57 -49 -58 L-55 -69Z"
        fill="#fffef0"
      />
      <path d="M-58 -87 L-80 -79 L-55 -78 L-50 -82Z" fill="#172332" />
      <path d="M-77 -80 L-58 -83" stroke="#9fb6a5" />
      <path v-if="singing" d="M-56 -81 L-75 -72 L-54 -76Z" fill="#483627" />
      <circle cx="-41" cy="-84" r="6" fill="#0d1a28" stroke="#f7bd6d" stroke-width="1.6" />
      <circle cx="-43" cy="-86" r="1.9" fill="white" />
      <path d="M-13 -72 Q1 -90 26 -72 Q48 -55 74 -25 L44 -31 Q-12 -34 -13 -72Z" fill="#16465b" />
      <path d="M-14 -72 Q1 -91 27 -70 L45 -49 L31 -53 L34 -48 Q8 -51 -14 -72Z" fill="#27989b" />
      <path d="M-11 -73 Q-1 -84 18 -73 Q4 -75 -11 -68Z" fill="#7adeca" />
      <path d="M-4 -63 Q10 -52 36 -48 L48 -42 Q12 -43 -4 -63Z" fill="#fef1c4" />
      <path d="M8 -48 L40 -38 M22 -39 L55 -33 M44 -46 L64 -31" stroke="#639496" stroke-width="2" />
      <path
        d="M-39 -55 L-36 -51 M-33 -52 L-30 -49 M-25 -55 L-22 -51 M-17 -45 L-14 -42 M-42 -61 L-39 -59"
        stroke="#c67c37"
        stroke-width="1.7"
      />
    </g>
  </g>
</template>

<style scoped>
@media (prefers-reduced-motion: no-preference) {
  .forest-flight-wing {
    animation: forest-wing 1.65s ease-in-out infinite alternate;
  }
  @keyframes forest-wing {
    to {
      transform: rotate(14deg) scaleY(0.6);
    }
  }
}
</style>
