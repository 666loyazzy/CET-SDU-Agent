<script setup lang="ts">
import { computed } from 'vue'
import OrchardFruit from './OrchardFruit.vue'
const props = defineProps<{ label: string; index: number }>()
const tall = computed(() => props.label.includes('高玻璃罐'))
const count = computed(() => parseInt(props.label, 10) || 0)
</script>

<template>
  <svg
    viewBox="0 0 124 92"
    aria-hidden="true"
    fill="none"
    stroke-linejoin="round"
    stroke-linecap="round"
  >
    <ellipse cx="62" cy="84" rx="52" ry="5" fill="#552911" opacity=".17" />
    <g v-if="index === 1">
      <rect x="7" y="7" width="110" height="77" rx="11" fill="#a6602b" />
      <rect
        x="9"
        y="4"
        width="106"
        height="73"
        rx="8"
        fill="#79452b"
        stroke="#efb969"
        stroke-width="5"
      />
      <g
        v-for="i in count"
        :key="i"
        :transform="`translate(${62 + (((i - 1) % 7) - (Math.min(7, count - Math.floor((i - 1) / 7) * 7) - 1) / 2) * 14.4} ${17 + Math.floor((i - 1) / 7) * 16.2})`"
      >
        <path fill="#be2833" d="M0-5C-9-10-9 6 0 7 9 6 9-10 0-5Z" />
        <circle cy="-1.3" r="5.8" fill="#f74835" />
        <path fill="#a9d95d" d="M0-5q0-4 6-4 0 4-6 4Z" />
        <circle cx="-2.7" cy="-3" r="1.65" fill="#ffe3b0" />
      </g>
      <path stroke="#f9d47c" stroke-width="3" d="M12 25v36m100-36v36M29 79h12m53 0H83" />
    </g>
    <g v-else-if="index === 4">
      <path fill="#eaa055" d="M24 6h76v49q-10 6 0 11v18H24V66q10-5 0-11Z" />
      <path
        fill="#ffedbd"
        stroke="#ab612d"
        stroke-width="2"
        d="M24 3h76v49q-10 6 0 11v18H24V63q10-5 0-11Z"
      />
      <path stroke="#b8774a" stroke-width="1.8" d="M30 9v37m64-37v37M30 68v7h64v-7" />
      <path stroke="#b8774a" stroke-width="1.5" stroke-dasharray="3 4" d="M34 58h56" />
      <path
        stroke="#b8774a"
        stroke-width="6"
        stroke-dasharray="1 4 1 6 2 5"
        stroke-linecap="butt"
        d="M37 67h52"
      />
      <OrchardFruit x="37" y="5" width="50" height="50" :label="label" />
    </g>
    <g
      v-else-if="label.includes('玻璃罐')"
      :transform="tall ? 'translate(3 0) scale(.95 1)' : 'translate(-12 20) scale(1.19 .76)'"
    >
      <path
        d="M35 14H89v8l6 5v50q0 7-8 7H37q-8 0-8-7V27l6-5Z"
        fill="#ace0dd"
        stroke="#376660"
        stroke-width="2.5"
      />
      <path d="M32 38q16-5 31 0t29 0v37q0 6-7 6H38q-6 0-6-6Z" fill="#81bbb1" />
      <OrchardFruit x="38" y="26" width="50" height="50" :label="label" />
      <rect
        x="30"
        y="6"
        width="63"
        height="13"
        rx="4"
        fill="#bb5938"
        stroke="#764630"
        stroke-width="2"
      />
      <path stroke="#f3a750" stroke-dasharray="1 6" stroke-width="2.5" d="M36 10H88" />
      <path stroke="#fffadd" stroke-width="3.5" d="M36 32V60m52 7v6H77M41 25h13" />
      <path stroke="#ffe290" stroke-width="2.8" d="M36 21q22 3 52 0" />
    </g>
    <g v-else>
      <path fill="#864827" d="m9 34 14-11h78l14 11-7 43H16Z" />
      <OrchardFruit x="11" y="15" width="44" height="44" :label="label" />
      <OrchardFruit x="68" y="15" width="44" height="44" :label="label" />
      <OrchardFruit x="34" y="1" width="54" height="54" :label="label" />
      <g v-if="index === 0">
        <path d="M10 43Q17 81 37 84H88Q108 80 114 43Z" fill="#aa602c" />
        <path
          d="M14 49q45 10 95 0m-90 9q43 9 87 0m-83 9q42 9 79 0M30 76q34 6 64 0"
          stroke="#e9a656"
          stroke-width="5"
        />
        <path
          d="m22 45 14 34m3-34 6 37m12-36 1 36m42-36-12 33m-4-35-7 38"
          stroke="#f7c26d"
          stroke-width="3"
        />
        <path d="M11 44Q64 51 113 44" stroke="#814522" stroke-width="10" />
        <path d="M11 42Q64 49 113 42" stroke="#f4b959" stroke-width="7" stroke-dasharray="9 4" />
      </g>
      <g v-else>
        <rect x="12" y="44" width="100" height="39" rx="3" fill="#874322" />
        <path stroke="#e69d55" stroke-width="16" stroke-linecap="square" d="M20 53h84M20 73h84" />
        <path stroke="#fee19a" stroke-width="2.5" d="M14 45h96M15 66h88" />
        <path stroke="#aa602e" stroke-width="2" d="M34 56h19m20-5h17M41 71h18m7 5h12" />
        <g v-for="x in [16, 99]" :key="x" :transform="`translate(${x} 0)`">
          <rect y="43" width="9" height="40" rx="1.5" fill="#ffc673" />
          <path stroke="#704531" stroke-width="4" d="M4 49h0m0 28h0" />
        </g>
      </g>
    </g>
  </svg>
</template>
