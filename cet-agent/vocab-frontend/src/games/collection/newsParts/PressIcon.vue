<script setup lang="ts">
defineProps<{ index: number; id: number }>()
</script>

<template>
  <svg
    viewBox="0 0 64 48"
    fill="none"
    stroke="#372238"
    stroke-width="2.5"
    stroke-linejoin="round"
    stroke-linecap="round"
    aria-hidden="true"
  >
    <!-- Call book portraits. -->
    <g v-if="index === 0" :transform="'translate(' + (id % 2 ? 30 : 33) + ' 0)'">
      <circle
        cy="24"
        r="23"
        :fill="['#ecc593', '#d2b2d6', '#8cd0ce', '#efaf9a'][id]"
        stroke="none"
      />
      <path d="M-19 44q1-13 19-13t19 13" :fill="['#886693', '#bd685d', '#436384', '#955470'][id]" />
      <path d="M-6 33v-7H6v7l-6 6Z" fill="#ffcc91" />
      <path v-if="id === 3" d="M-16 30Q-21 4 0 4t16 26Z" fill="#55334b" />
      <rect x="-12" y="8" width="24" height="22" rx="10" fill="#ffd39e" />
      <path v-if="id === 2" d="M-12 13l-3-6Q-3 0 14 7l-2 6H-12l4 3h24" fill="#74649c" />
      <path
        v-else-if="id === 1"
        d="M-12 20Q-21 1 2 6q19-1 10 15l-5-9Q-4 19-12 14Z"
        fill="#713d42"
      />
      <path v-else d="M-12 20q-6-17 9-15 19-2 15 14L4 11Q-2 16-12 16Z" fill="#49334a" />
      <path d="M-5 20v1m10-1v1m-7 4q2 2 4 0" />
      <g v-if="id === 1 || id === 3" stroke-width="1.5">
        <circle cx="-5" cy="20" r="4" />
        <circle cx="5" cy="20" r="4" />
        <path d="M-1 20h2" />
      </g>
      <g v-if="id === 0" transform="translate(-16 35)" stroke-width="2">
        <rect width="19" height="12" y="-3" rx="2" fill="#755a75" />
        <circle cx="10" cy="3" r="4" fill="#a6dddf" />
      </g>
      <path v-if="id === 3" d="m4 37 10 2 10-4v9l-10 3-10-1Z" fill="#ffebba" />
    </g>
    <!-- Contact sheet. -->
    <g v-else-if="index === 2">
      <g v-if="id === 0">
        <path d="M6 39V8h42l9 18v13Z" fill="#f7ad55" />
        <path d="M12 14h10v11H12zm29 0h6l5 11H41Z" fill="#ffe5a7" />
        <path d="M27 38V14h10v24" fill="#604264" />
        <circle v-for="x in [15, 47]" :key="x" :cx="x" cy="39" r="5" fill="#8c6480" />
      </g>
      <g v-else-if="id === 1">
        <path d="M6 17 32 3l26 14ZM10 18h44v22H10z" fill="#a36a81" />
        <path d="M15 39V22h7v17m7 0V22h6v17m7 0V22h7v17" fill="#faaf81" />
        <path d="M4 41h56" stroke-width="5" />
      </g>
      <g v-else>
        <circle cx="32" cy="38" r="6" fill="#f69568" />
        <path d="M12 35q8-8 8-15a12 12 0 0 1 24 0q0 8 8 15Z" fill="#ffc364" />
        <path d="M8 25q-4-10 5-16m38 0q9 6 5 16M32 7V4" />
      </g>
    </g>
    <!-- Street map landmarks. -->
    <g v-else-if="index === 6">
      <g v-if="id === 0">
        <path d="M13 42v-9Q-4 25 9 16q7-17 20-9 14-9 24 7 12 10-2 18v10Z" fill="#ffcc85" />
        <path d="M17 24q0-6 6-8m5 8q0-6 6-8m6 8q0-6 6-8M14 36h36" stroke="#a56753" />
      </g>
      <g v-else-if="id === 1">
        <path d="M12 20h40v23H12Z" fill="#f5cb9b" />
        <path d="M18 30h14v13H18Zm22-1h6v6h-6Z" fill="#765171" />
        <path d="M7 17l7-11h36l7 11q0 11-12 4-7 7-13 0-6 7-13 0-12 7-12-4Z" fill="#dc7869" />
        <path d="M23 9l-3 9m21-9 3 9" stroke="#fff1b5" stroke-width="6" />
      </g>
      <g v-else-if="id === 2">
        <path d="M19 44V16h26v28Z" fill="#e28e72" />
        <path d="M14 17 32 3l18 14Z" fill="#785172" />
        <circle cx="32" cy="28" r="9" fill="#ffebbe" />
        <path d="M32 23v5h5M16 44h32" />
      </g>
      <g v-else>
        <path d="M6 37V25h52v12H49q-17-15-34 0Z" fill="#ed9975" />
        <path d="M6 23 15 8q17 24 34 0l9 15M15 7v18M49 7v18" />
        <path d="M5 42q5-4 11-1t11 0q5-4 11 0t11 0 10 0" stroke="#477483" />
      </g>
    </g>
  </svg>
</template>
