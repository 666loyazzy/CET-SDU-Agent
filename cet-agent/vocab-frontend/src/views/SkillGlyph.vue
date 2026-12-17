<script setup lang="ts">
defineProps<{ name: string }>()
const paths: Record<string, string> = {
  teaching: 'M3 4h18v13H3zM8 21l4-4 4 4M7 12l3-3 3 2 4-4',
  restore: 'M3 4v6h6M3 10a9 9 0 1 1 1 7',
  switch: 'm16 3 4 4-4 4M4 7h16M8 21l-4-4 4-4m12 4H4',
  search: 'M17 10a7 7 0 1 1-14 0 7 7 0 0 1 14 0Zm-2 5 6 6',
  link: 'M10 14l4-4m-6 1-3 3a4 4 0 1 0 5.7 5.7l3-3M16 13l3-3a4 4 0 1 0-5.7-5.7l-3 3',
  spark: 'M10 3c1 6 2 8 8 9-6 1-7 3-8 9-1-6-2-8-8-9 6-1 7-3 8-9Zm9-2v6m-3-3h6',
  history: 'M3 4v6h6M3 10a9 9 0 1 1 1 7m8-10v5l3 2',
  upload: 'M12 16V3m-5 5 5-5 5 5M3 15v5h18v-5',
  download: 'M12 3v12m-5-5 5 5 5-5M4 16v4h16v-4',
  steps: 'M3 5h2m4 0h12M3 12h2m4 0h12M3 19h2m4 0h12',
  notes: 'M5 3h14v18H5zM9 8h6m-6 4h6m-6 4h3',
  close: 'M6 6l12 12M18 6 6 18',
  back: 'm14 5-7 7 7 7',
  plus: 'M12 5v14M5 12h14',
  arrow: 'M4 12h16m-6-6 6 6-6 6',
  check: 'm4 12 5 5L20 6',
  lock: 'M5 10h14v11H5zM8 10V7a4 4 0 1 1 8 0v3m-4 4v3',
  share: 'M8 12a3 3 0 1 1-6 0 3 3 0 0 1 6 0Zm13-7a3 3 0 1 1-6 0 3 3 0 0 1 6 0Zm0 14a3 3 0 1 1-6 0 3 3 0 0 1 6 0ZM8 11l7-5M8 13l7 5'
}
const paints: Record<string, string> = {
  'style-socratic': '#3154be', 'style-exam': '#bf5323', 'style-guided': '#11766e',
  阅读: '#2768ce', 写作: '#8c50d4', 听力: '#087e78', 口语: '#e06346',
  词汇: '#bf720c', 翻译: '#c04178', 综合: '#4754bb'
}
</script>

<template>
  <svg v-if="paints[name]" class="skill-art" viewBox="0 0 56 56" width="54" height="54" :style="{color: paints[name]}" aria-hidden="true">
    <rect x="1" y="1" width="54" height="54" rx="15" fill="currentColor"/>
    <path fill="white" opacity=".12" d="M1 34V16Q1 1 16 1H40Q52 1 54 13L1 41Z"/>
    <path fill="#0a1646" opacity=".13" d="M55 24v16q0 15-15 15H16Q5 55 2 45Z"/>
    <g fill="white" stroke-linejoin="round" stroke-linecap="round">
      <g v-if="name==='style-socratic'">
        <path d="M11 13h34v25H26l-9 8v-8h-6z"/>
        <path d="M23 22a5 5 0 1 1 7 4q-2 1-2 3" fill="none" stroke="currentColor" stroke-width="3.5"/>
        <circle cx="28" cy="33" r="1.8" fill="currentColor"/>
      </g>
      <g v-else-if="name==='style-exam'">
        <circle cx="28" cy="30" r="15" fill="none" stroke="white" stroke-width="3"/>
        <path d="M24 9h8m-4 1v4m12 5 3-3" stroke="white" stroke-width="3"/>
        <path d="M30 18 20 32h7l-1 10 10-15h-7z" fill="#ffe8a7"/>
      </g>
      <g v-else-if="name==='style-guided'">
        <path d="M11 33h9v10h-9z" opacity=".6"/><path d="M23 25h9v18h-9z" opacity=".8"/>
        <path d="M35 16h9v27h-9z"/><circle cx="15" cy="18" r="5" fill="#ffde7e"/>
      </g>
      <g v-else-if="name==='阅读'">
        <path d="M10 16q9-1 17 4v23q-8-5-17-4Z" opacity=".76"/>
        <path d="M46 16q-9-1-17 4v23q8-5 17-4Z"/>
        <path fill="#ffca58" d="M35 13h6v16l-3-3-3 3Z"/>
      </g>
      <g v-else-if="name==='写作'">
        <path d="m12 44 6-19 12-5 7 7-5 12Z"/>
        <path d="m31 16 6-6 10 10-6 6Z" fill="#ffc870"/>
        <path d="m12 44 12-12" stroke="currentColor" stroke-width="2"/>
        <circle cx="24" cy="32" r="3.5" fill="currentColor"/>
      </g>
      <g v-else-if="name==='听力'" stroke-width="4" fill="none">
        <path d="M10 33v-5a18 18 0 0 1 36 0v5M14 28v11m28-11v11" stroke="white"/>
        <path d="M22 28v6m6-12v18m6-13v8" stroke="#9ff5ca"/>
      </g>
      <g v-else-if="name==='口语'">
        <path fill="#ffcb76" d="M23 35h12q10 0 10-11 6 3 5 10-1 7-7 8l1 7-10-7q-9 0-11-7"/>
        <path d="M12 45l2-9Q7 32 8 24q0-13 17-13 16 0 16 13T23 38Z"/>
        <path stroke="currentColor" stroke-width="4" d="M17 24h.1m7 0h.1m7 0h.1"/>
      </g>
      <g v-else-if="name==='词汇'">
        <rect x="9" y="10" width="25" height="32" rx="4" transform="rotate(-13 22 26)" fill="#ffdb87"/>
        <g transform="rotate(10 33 29)">
          <rect x="19" y="12" width="27" height="33" rx="4"/>
          <path d="m26 36 6-16 7 16m-10-5h7" fill="none" stroke="currentColor" stroke-width="3"/>
        </g>
      </g>
      <g v-else-if="name==='翻译'" fill="none" stroke="white" stroke-width="3">
        <path d="M9 16h23m-12-5v5m7 1Q24 31 10 35m5-13q4 8 12 10"/>
        <path d="m27 44 9-22 10 22m-15-8h11" stroke="#ffd699"/>
      </g>
      <g v-else>
        <path d="m8 33 20 10 20-10v5L28 48 8 38Z" fill="#80dce8"/>
        <path d="m8 24 20 10 20-10v5L28 39 8 29Z" opacity=".7"/>
        <path d="M8 19 28 9l20 10-20 10Z"/>
      </g>
    </g>
  </svg>
  <svg v-else width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round" aria-hidden="true">
    <path :d="paths[name]"/>
  </svg>
</template>
