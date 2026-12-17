<script setup lang="ts">
defineProps<{ arrived: boolean }>()
</script>
<template>
  <!-- 纸鸢号，邮戳、机翼和飞行员共用一组局部坐标。 -->
  <g stroke="#292250" stroke-width="2.6" stroke-linejoin="round" stroke-linecap="round">
    <g transform="translate(-58 5)" stroke="none">
      <path
        class="orb-flare"
        d="M3 -16Q-25-21-50-7L-77 0Q-48 13-28 9L-38 17Q-8 20 3 12Z"
        fill="#ff8657"
      />
      <path
        class="orb-flare"
        d="M-2 -11Q-15-15-61 0Q-28 4-26 1L-34 11Q-13 14 2 7Z"
        fill="#ffe589"
      />
      <path d="M0 -7 -33 -1 -13 2 -18 6 0 5" fill="#fffce4" />
      <path d="M-77 -8h-8m20 20h-18m37-31h-16" stroke="#ffb663" stroke-width="2" />
    </g>
    <path d="M-48-6-68-56Q-68-62-60-60L-15-24Z" fill="#f57555" />
    <path d="M-64-49-50-38-38-20-58-32Z" fill="#ffcd78" stroke="none" />
    <path d="M-45-8-64 54Q-62 59-55 56L-7 22Z" fill="#b74658" />
    <path d="M-30-5-22-42-38-60" fill="none" stroke="#f5d2a8" stroke-width="3" />
    <circle cx="-38" cy="-60" r="5" :fill="arrived ? '#83ffba' : '#ff9472'" />
    <path d="M-45-19-65-15-65 24-46 27Z" fill="#736395" />
    <path d="M-59-14v38m7-38v38" stroke="#342852" stroke-width="3.2" />
    <path d="M-38 18Q-12 2 44 21Q42 45 6 44L-29 40Z" fill="#88749f" />
    <path
      d="M-51-7Q-56-25-35-26L40-29Q70-26 88 0L89 12Q64 38 4 36L-38 29Q-50 28-51 15Z"
      fill="#f59c69"
    />
    <path d="M-47-20Q-39-27 16-25L50-24Q69-22 87 2Q43 21-49 13Z" fill="#fff2d7" stroke="none" />
    <path d="M-50-1Q12 10 82-4L90 6Q79 26-48 21Z" fill="#e35852" stroke="none" />
    <path d="M64-17Q79-15 94 4Q97 15 67 23Q74 5 64-17" fill="#e85f59" />
    <path d="M71-13 86 0" stroke="#ffa56a" stroke-width="3" />
    <path d="M-9-21Q-8-59 27-60Q58-60 63-21L63-8Q38 2-9-7Z" fill="#87cfec" stroke-width="3.5" />
    <path d="M-4-18Q-2-48 20-50Q49-58 58-20V-9Q35-3-5-7Z" fill="#455999" stroke="none" />
    <!-- 猫咪邮差 -->
    <g transform="translate(28 -23)" stroke-width="2">
      <path d="M-17 1-18-19-7-13Q0-16 7-13L16-19 18-3Q22 16 0 16T-17 1" fill="#f4b462" />
      <path d="M-16-1Q-9-8-6-6Q0-1 8-7L16-3Q20 13 0 13Q-17 13-16-1" fill="#fff0cd" stroke="none" />
      <path d="M-4-13v4M2-14v3" stroke="#c67a59" />
      <path v-if="!arrived" d="M-7-1v3M10-1v3" stroke-width="3.2" />
      <path v-else d="M-10 1q3-6 6 0M7 1q3-6 6 0" fill="none" />
      <path d="M-2 4Q0 7 2 4Q4 7 6 4" fill="none" stroke-width="1.4" />
      <path d="M-13 4h3m21 0h3" stroke="#fa8877" />
      <rect x="-22" y="-7" width="8" height="14" rx="4" fill="#e0644b" />
      <path d="M-17 6Q-15 11-6 10" fill="none" />
      <ellipse cx="-6" cy="10" rx="3" ry="1.3" fill="#6b7899" />
    </g>
    <path d="M0-34Q5-49 21-53M28-54h3" fill="none" stroke="#e7faff" stroke-width="4" />
    <path d="M-11-12Q34-5 64-13L64-5Q44 5-11-2Z" fill="#f1d7b4" />
    <path d="M-41 0Q-23-1-13 1L-40 43Q-47 48-57 44L-42 0" fill="#e46159" />
    <path d="M-47 18-26 18-31 27-50 27Z" fill="#ffcb81" stroke="none" />
    <path d="M-36-5-16-4V9L-36 8Z" fill="#fff0cf" stroke-width="1.4" />
    <path d="M-35-4-26 3-17-3" stroke="#dc654e" stroke-width="1.6" fill="none" />
    <path d="M21 9h20M31 15h8" stroke="#ffe3a4" stroke-width="3.2" />
    <circle cx="53" cy="12" r="5.5" :fill="arrived ? '#61fac4' : '#ffe998'" />
    <path d="M16 40h12m-51-5h11" stroke="#59486b" stroke-width="3" />
  </g>
</template>
<style scoped>
.orb-flare {
  transform-origin: right center;
  transform-box: fill-box;
  animation: orb-burning 0.28s ease-in-out infinite alternate;
}
.orb-flare:nth-child(2) {
  animation-delay: -0.14s;
}
@keyframes orb-burning {
  to {
    transform: scaleX(0.75);
  }
}
@media (prefers-reduced-motion: reduce) {
  .orb-flare {
    animation: none;
  }
}
</style>
