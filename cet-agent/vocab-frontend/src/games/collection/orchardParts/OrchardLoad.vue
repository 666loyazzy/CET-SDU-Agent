<script setup lang="ts">
import OrchardFruit from './OrchardFruit.vue'
import OrchardGoods from './OrchardGoods.vue'
defineProps<{ index: number; labels: string[]; size: number; ready: boolean }>()
</script>

<template>
  <svg
    viewBox="0 0 300 110"
    fill="none"
    stroke-linecap="round"
    stroke-linejoin="round"
    aria-hidden="true"
  >
    <ellipse
      cx="150"
      cy="100"
      :rx="[95, 80, 132, 143, 103][index]"
      ry="6"
      fill="#714426"
      opacity=".17"
    />
    <g v-if="index === 0">
      <path d="M61 57Q79 5 149 5t88 52" stroke="#914726" stroke-width="10" />
      <path d="M61 54Q79 4 149 4t88 50" stroke="#ffc767" stroke-width="5" stroke-dasharray="3 3" />
      <path fill="#824021" d="M50 56Q150 24 250 56L215 96H85Z" />
    </g>
    <g v-else-if="index === 1">
      <path d="M66 103l8-27h152l8 27Z" fill="#256961" />
      <path fill="#4ca799" d="M79 78h143l3 16H74Z" />
      <rect x="97" y="79" width="106" height="19" rx="3" fill="#1c3833" />
      <path stroke="#e8a346" stroke-width="10" d="M73 74h155" />
      <path stroke="#ffe7a2" stroke-width="4" d="M70 70h159" />
      <text x="150" y="94" font-size="15" font-weight="800" text-anchor="middle" fill="#daffb1">
        {{ labels[0] || '—' }}
      </text>
      <circle cx="86" cy="88" r="4" :fill="ready ? '#ffec79' : '#f07e47'" />
      <circle cx="215" cy="88" r="4" fill="#ffde78" />
    </g>
    <g v-else-if="index === 2">
      <path fill="#c54543" d="M46 31h208l36 69H10Z" />
      <path fill="#fff0ce" d="M46 27h208l36 69H10Z" />
      <path
        d="M46 34h208M33 56h234M17 84h266M72 27 51 96m45-69L79 96m42-69-10 69m39-69v69m29-69 9 69m15-69 16 69m11-69 20 69"
        stroke="#ec5b53"
        opacity=".62"
        stroke-width="11"
        stroke-linecap="butt"
      />
      <path
        d="M15 98h268"
        stroke="#ffdfa6"
        stroke-width="6"
        stroke-dasharray="3 6"
        stroke-linecap="butt"
      />
    </g>
    <g v-else-if="index === 3">
      <rect x="68" y="5" width="221" height="84" rx="9" fill="#226059" />
      <rect x="74" y="10" width="211" height="72" rx="5" fill="#6c4736" />
      <path stroke="#8d6144" stroke-width="2.5" d="M78 23h203M78 45h203M78 67h203" />
      <path d="M70 19H38q-9 1-13 12L9 59v33h61Z" fill="#3ca793" />
      <path d="M16 56 33 26h27v30Z" fill="#173e45" stroke="#ffe8ac" stroke-width="3" />
      <path d="M26 53 37 29h19Z" fill="#6cbfc4" />
      <rect x="12" y="68" width="13" height="9" rx="3" fill="#ffe8a7" />
      <path d="M49 63h8M10 90h281" stroke="#15413e" stroke-width="6" />
      <path stroke="#ffc35c" stroke-width="4" d="M74 84h210" />
      <path d="M292 83V14" stroke="#ec7742" stroke-width="6" stroke-dasharray="14 10" />
      <g v-for="x in [39, 247]" :key="x">
        <circle :cx="x" cy="92" r="17" fill="#30303c" />
        <circle :cx="x" cy="92" r="10" fill="#ffdb99" />
        <circle :cx="x" cy="92" r="5" fill="#897462" />
      </g>
    </g>
    <g v-else>
      <rect x="45" y="12" width="210" height="87" rx="10" fill="#742d3f" />
      <rect
        x="48"
        y="8"
        width="204"
        height="85"
        rx="7"
        fill="#fff1c2"
        stroke="#b36139"
        stroke-width="3"
      />
      <path d="M150 10v81" stroke="#b57746" stroke-width="4" />
      <path stroke="#925023" stroke-width="2" stroke-dasharray="1 5" d="M55 15h190M55 87h190" />
    </g>
    <g
      v-for="i in size"
      :key="i"
      :transform="`translate(${index === 3 ? 111 + (i - 1) * 68 : index === 1 ? 150 : 150 + (i === 1 ? -1 : 1) * (index === 2 ? 55 : index === 4 ? 49 : 37)} ${[40, 36, 44, 48, 50][index]})`"
    >
      <g v-if="labels[i - 1]" :key="labels[i - 1]" class="orch-drop">
        <OrchardFruit
          v-if="index === 0"
          :label="labels[i - 1]"
          x="-38"
          y="-38"
          width="76"
          height="76"
        />
        <OrchardGoods
          v-else
          :index="index"
          :label="labels[i - 1]"
          x="-62"
          y="-46"
          width="124"
          height="92"
          :transform="`scale(${[1, 0.81, 0.95, 0.59, 0.89][index]})`"
        />
        <g v-if="index === 4" transform="translate(18 10) rotate(-18)">
          <circle r="12" stroke="#bc3841" stroke-width="2.2" fill="#fff9ce" />
          <path d="m-5 0 4 4 7-9" stroke="#bc3841" stroke-width="3" />
        </g>
      </g>
      <g v-else>
        <rect
          x="-28"
          y="-20"
          width="56"
          height="40"
          rx="10"
          :fill="index === 3 ? '#452f27' : '#fff8d9'"
          :stroke="index === 3 ? '#ffdaa5' : '#bf8040'"
          stroke-dasharray="5 4"
          stroke-width="1.7"
        />
        <text
          v-if="index === 3"
          text-anchor="middle"
          y="6"
          fill="#ffe9b1"
          font-size="17"
          font-weight="800"
        >
          {{ i }}
        </text>
        <path v-else d="M-7 0H7M0-7V7" stroke="#a85f2c" stroke-width="3" />
      </g>
      <g v-if="index === 3 && labels[i - 1]">
        <circle cx="-20" cy="-20" r="10" fill="#fce8ad" />
        <text x="-20" y="-16" text-anchor="middle" fill="#582e19" font-size="12" font-weight="800">
          {{ i }}
        </text>
      </g>
    </g>
    <g v-if="index === 0">
      <path d="M48 55q102 12 204 0l-17 38q-85 16-170 0Z" fill="#b2612e" />
      <path
        d="M55 64q95 14 190 0M60 75q90 13 180 0M66 86q84 13 168 0"
        stroke="#eda450"
        stroke-width="8"
      />
      <path
        stroke="#ffcc7d"
        stroke-width="4"
        d="m77 64 11 30m14-28 8 31m17-29 3 30m93-34-11 30m-14-28-8 31m-16-29-4 30"
      />
      <path d="M48 55q102 12 204 0" stroke="#75361f" stroke-width="12" />
      <path d="M48 54q102 12 204 0" stroke="#ffd077" stroke-width="8" stroke-dasharray="8 5" />
      <path fill="#a12631" d="m142 62-7 39 16-6 14 7-7-40" />
      <path fill="#e63e38" d="M150 69c-42-35-44 34 0 5 43 30 44-40 0-5" />
      <circle cx="150" cy="71" r="9" fill="#ffac58" />
    </g>
  </svg>
</template>
<style scoped>
@keyframes orch-drop {
  from {
    transform: translateY(-24px) scale(0.87);
    opacity: 0.3;
  }
  65% {
    transform: translateY(3px) scale(1.05);
  }
}
@media (prefers-reduced-motion: no-preference) {
  .orch-drop {
    animation: orch-drop 0.32s ease-out;
  }
}
</style>
