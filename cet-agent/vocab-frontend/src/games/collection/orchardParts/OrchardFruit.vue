<script setup lang="ts">
import { computed } from 'vue'

const props = defineProps<{ label: string }>()
const fruit = computed(
  () =>
    ['苹果干', '梨', '李子', '桃', '葡萄', '樱桃', '莓果', '无花果', '橙'].find((f) =>
      props.label.includes(f)
    ) ?? '苹果'
)
const round = {
  李子: ['#562555', '#864688', '#ad6fa9'],
  桃: ['#e55142', '#ff9060', '#ffd67e'],
  橙: ['#c95523', '#f68c19', '#ffba27'],
  苹果: ['#aa2130', '#e83d35', '#ff7251']
}
const colors = computed(() => round[fruit.value as keyof typeof round] ?? round.苹果)
</script>

<template>
  <svg
    viewBox="0 0 64 64"
    aria-hidden="true"
    fill="none"
    stroke-linecap="round"
    stroke-linejoin="round"
  >
    <g v-if="fruit === '苹果干'">
      <g
        v-for="(position, i) in [
          'translate(17 25) rotate(-18)',
          'translate(42 23) rotate(20)',
          'translate(32 42) rotate(-13)'
        ]"
        :key="i"
        :transform="position"
      >
        <ellipse rx="12" ry="10.5" stroke="#ba4b27" stroke-width="11" />
        <ellipse cy="-2.3" rx="12" ry="10.5" stroke="#efab4d" stroke-width="11" />
        <ellipse cy="-2.3" rx="12" ry="10.5" stroke="#ffdf91" stroke-width="8" />
        <path d="M-11 -4l3 -1m18 6 3 1M0 10l3 2M-2 -14l2 3" stroke="#d78637" stroke-width="2" />
      </g>
    </g>
    <g v-else-if="fruit === '梨'">
      <path fill="#75932a" d="M32 11c13 1 9 13 17 20 13 11 6 30-16 30S4 43 15 32c8-9 5-21 17-21Z" />
      <path fill="#c2d539" d="M31 11c11 0 10 15 16 23 7 11-1 21-16 21S7 42 15 32c8-9 5-21 16-21Z" />
      <path fill="#f7e677" d="M29 14c-5 5-2 11-6 21s3 13 1 14c-9-2-12-9-6-17 5-6 5-15 11-18" />
      <path stroke="#844c20" stroke-width="3.5" d="M32 15Q31 6 24 3" />
      <path fill="#28884e" d="M31 11Q37-2 52 5q-7 10-21 6" />
      <path stroke="#917d29" stroke-width="2" d="M39 41h0m3-4h0m1 6h0m-7 1h0m-9-18h0" />
    </g>
    <g v-else-if="fruit === '樱桃'">
      <path d="M16 40Q33 26 32 5q2 16 15 30" stroke="#714626" stroke-width="3" />
      <path fill="#31804c" d="M31 8Q14 1 5 17q20 1 26-9" />
      <path fill="#81ba55" d="M32 7q15-7 25 6-11 6-25-6" />
      <g v-for="x in [17, 46]" :key="x" :transform="`translate(${x} ${x === 17 ? 46 : 37})`">
        <circle r="14.8" fill="#8c1034" />
        <circle cx="-1" cy="-3" r="12" fill="#e91f40" />
        <path d="M-9 -4l4-4" stroke="#ffb4a5" stroke-width="4" />
      </g>
    </g>
    <g v-else-if="fruit === '葡萄' || fruit === '莓果'">
      <path stroke="#603820" stroke-width="4" d="M33 17L42 3" />
      <path fill="#478740" d="M36 10Q20-6 5 10l8 1-6 4 10 2-1 5q15 0 20-12" />
      <g
        v-for="(p, i) in fruit === '葡萄'
          ? [
              [32, 53],
              [23, 42],
              [41, 41],
              [14, 29],
              [33, 29],
              [51, 28],
              [23, 19],
              [41, 17],
              [34, 35]
            ]
          : [
              [19, 27],
              [43, 21],
              [48, 43],
              [19, 46],
              [31, 33]
            ]"
        :key="i"
        :transform="`translate(${p[0]} ${p[1]}) scale(${fruit === '葡萄' ? 1 : 1.42})`"
      >
        <circle r="10.5" :fill="fruit === '葡萄' ? '#45225e' : '#1f2e55'" />
        <circle
          cx="-1"
          cy="-1.8"
          r="8.6"
          :fill="fruit === '葡萄' ? (i % 2 ? '#8c4daf' : '#69378e') : i % 2 ? '#4364a1' : '#365285'"
        />
        <circle cx="-4.5" cy="-5" r="2.3" fill="#faeeff" opacity=".64" />
        <path v-if="fruit === '莓果'" fill="#202952" d="m0-5 2 3 4 1-3 2v4L0 3l-4 1 1-4-2-3 4 1Z" />
      </g>
    </g>
    <g v-else-if="fruit === '无花果'">
      <path fill="#49224d" d="M12 6q6 7 3 17C-21 64 48 74 43 38 40 22 22 23 17 5Z" />
      <path fill="#845389" d="M16 17C17 27 1 39 11 48c-4-13 10-17 5-31M19 12q5 11 3 24 8-9-3-24" />
      <path fill="#722647" d="M48 10c-3 11-18 12-23 26C14 62 61 74 62 42 62 31 48 26 52 11Z" />
      <path fill="#ffda93" d="M48 17c-7 10-16 11-19 22C22 60 57 67 58 43c1-9-10-15-10-26" />
      <path fill="#dd4762" d="M46 24c-4 6-14 9-14 19-1 14 23 16 23 0 0-8-8-12-9-19" />
      <path
        stroke="#ffd87c"
        stroke-width="2"
        d="m38 40 1 1m2-6 1 1m6 9 1 1m-11 1 1-1m4 4v-2m6-11 1 2m-6 2h0"
      />
    </g>
    <g v-else>
      <path
        :fill="colors[0]"
        d="M32 15C15 7 3 21 6 37 8 52 22 66 32 59c13 5 25-8 27-23C61 18 46 8 32 15"
      />
      <path
        :fill="colors[1]"
        d="M32 15C15 7 3 21 6 37 10 55 27 58 36 53 47 51 55 41 54 28S44 12 32 15"
      />
      <path :fill="colors[2]" d="M32 15C16 9 4 20 6 34s17 13 25 7 10-15 1-26" />
      <path
        v-if="fruit === '桃' || fruit === '李子'"
        :stroke="colors[0]"
        stroke-width="2.2"
        d="M34 19q19 15 0 36"
        opacity=".55"
      />
      <path
        v-if="fruit === '橙'"
        stroke="#be4d0e"
        stroke-width="2.4"
        d="M37 44h0m3-5h0m1 7h0m4-4h0m-10 7h0"
      />
      <path stroke="#694021" stroke-width="3.8" d="M32 18Q34 11 26 3" />
      <path fill="#186547" d="M31 13Q36-3 56 4 48 18 31 13" />
      <path fill="#66a943" d="M31 13Q36-3 56 4 39 6 31 13" />
      <path stroke="#fff7c5" stroke-width="5" d="M14 29q1-5 6-7" opacity=".86" />
      <circle cx="13.5" cy="36" r="2.4" fill="#fff7c5" opacity=".75" />
    </g>
  </svg>
</template>
