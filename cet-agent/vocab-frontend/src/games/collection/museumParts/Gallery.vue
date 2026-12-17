<script setup lang="ts">
defineOptions({ name: 'MuseumGallery' })
import { useId } from 'vue'

defineProps<{ index: number }>()
const id = 'mm-hall-' + useId()
const paint = (name: string) => 'url(#' + id + name + ')'
const sky = ['#784058', '#26596c', '#564052', '#2f646c', '#3d456e', '#3c3e51', '#624448', '#5a2947']
</script>

<template>
  <svg width="1000" height="240" viewBox="0 0 1000 240" aria-hidden="true">
    <defs>
      <radialGradient :id="id + 'wall'" cx=".5" cy=".35" r=".7">
        <stop :stop-color="sky[index]" />
        <stop offset=".72" stop-color="#14263e" />
        <stop offset="1" stop-color="#0c192e" />
      </radialGradient>
      <linearGradient :id="id + 'window'" x1="0" x2="0" y1="0" y2="1">
        <stop stop-color="#142753" />
        <stop offset=".5" stop-color="#436593" />
        <stop offset=".83" stop-color="#91bfc4" />
        <stop offset="1" stop-color="#efa87c" />
      </linearGradient>
      <linearGradient :id="id + 'bronze'">
        <stop stop-color="#452c36" />
        <stop offset=".3" stop-color="#b47348" />
        <stop offset=".42" stop-color="#efbd74" />
        <stop offset=".6" stop-color="#864945" />
        <stop offset=".85" stop-color="#593844" />
        <stop offset="1" stop-color="#1a2438" />
      </linearGradient>
      <radialGradient :id="id + 'shine'">
        <stop stop-color="#fffce0" />
        <stop offset=".25" stop-color="#ffd473" stop-opacity=".62" />
        <stop offset=".6" stop-color="#fb8940" stop-opacity=".2" />
        <stop offset="1" stop-color="#ee7225" stop-opacity="0" />
      </radialGradient>
      <linearGradient :id="id + 'floor'" x1="0" x2="0" y1="0" y2="1">
        <stop stop-color="#0d1828" />
        <stop offset=".45" stop-color="#25445a" />
        <stop offset="1" stop-color="#131a33" />
      </linearGradient>
      <pattern :id="id + 'tiles'" patternUnits="userSpaceOnUse" width="24" height="16">
        <path d="M12 0L24 8L12 16L0 8Z" fill="none" stroke="#deac84" stroke-width=".55" />
        <circle cx="12" cy="8" r="1" fill="#e7bea1" />
      </pattern>
      <pattern :id="id + 'stars'" patternUnits="userSpaceOnUse" width="57" height="62">
        <g fill="#fffbd4">
          <circle cx="7" cy="46" r="1" />
          <circle cx="13" cy="39" r=".6" />
          <circle cx="19" cy="20" r=".6" />
          <circle cx="2" cy="6" r=".9" />
          <path d="M37 20L38 24L41 25L38 26L37 30L36 26L33 25L36 24Z" />
          <circle cx="49" cy="54" r="1" />
          <circle cx="35" cy="6" r=".6" />
        </g>
      </pattern>
    </defs>
    <rect width="1000" height="240" :fill="paint('wall')" />
    <rect width="1000" height="199" :fill="paint('tiles')" opacity=".12" />
    <path d="M0 170H1000M0 175H1000M0 195H1000" stroke="#ba7a53" opacity=".45" fill="none" />
    <path d="M0 190H1000" stroke="#0d1529" stroke-width="6" />
    <path d="M0 198H1000V240H0Z" :fill="paint('floor')" />
    <path d="M0 200H1000M0 209H1000M0 226H1000" stroke="#8faab6" stroke-width=".6" opacity=".35" />
    <path
      v-for="i in 15"
      :key="i"
      :d="'M' + (500 + (i - 8) * 68) + ' 199l' + (i - 8) * 37 + ' 42'"
      stroke="#51768a"
      opacity=".45"
    />
    <path d="M304 242L378 197H622L696 242" fill="#542642" stroke="#aa7356" stroke-width="3" />
    <path d="M324 242L389 197H611L676 242" fill="#733448" stroke="#cc945d" />
    <g v-for="side in [0, 1]" :key="side" :transform="side ? 'translate(1000 0) scale(-1 1)' : ''">
      <path
        d="M54 192V83C54 -17 208 -17 208 83V192Z"
        fill="#0b192e"
        stroke="#996143"
        stroke-width="2"
      />
      <path
        d="M66 182V86C66 -5 196 -5 196 86V182Z"
        :fill="paint('window')"
        stroke="#cd9362"
        stroke-width="2"
      />
      <path d="M68 172V87C68 -3 194 -3 194 87V172Z" :fill="paint('stars')" />
      <g v-if="!side">
        <circle cx="153" cy="65" r="42" fill="#f9ffe0" opacity=".12" />
        <circle cx="153" cy="65" r="32" fill="#fff4cc" opacity=".2" />
        <path d="M167 45A24 24 0 1 1 136 80Q168 89 167 45" fill="#fff5ca" />
      </g>
      <path
        d="M68 154L89 137L98 137V106L101 98L103 107V127H117L134 110L147 129H163V109L171 94L178 110V121L195 133V181H68Z"
        fill="#355275"
      />
      <path
        d="M67 160L83 151V142H87V150L99 155L122 138L134 152H141V142H152V147L173 139L185 146H195V181H67Z"
        fill="#1c3554"
      />
      <path
        d="M87 162V168M94 162V168M119 154V160M126 154V160M171 150V156M178 150V156"
        stroke="#ffcf81"
        stroke-width="3"
      />
      <path
        d="M68 101H194M68 142H194M131 18V180M98 29V180M164 29V180M66 85L131 39L196 85M66 70L131 24L196 70"
        stroke="#142743"
        stroke-width="3"
        fill="none"
      />
      <path d="M64 181H198V192H64Z" fill="#452f39" stroke="#ab7046" stroke-width="2" />
      <path d="M77 181H187" stroke="#c5966b" stroke-width="3" />
      <path d="M46 184L0 233H196L183 184Z" fill="#9ca8ce" opacity=".09" />
      <path d="M208 0H400L378 14H259L247 114L216 129Z" fill="#111c32" opacity=".48" />
      <g v-for="x in [30, 225, 323]" :key="x" :transform="'translate(' + x + ' 0)'">
        <path d="M-10 3H10L7 188H-7Z" :fill="paint('bronze')" stroke="#170f22" stroke-width="2" />
        <path d="M-4 25V161M3 25V161" stroke="#ffdca4" opacity=".42" />
        <path
          d="M-18 5H18L12 17H-12ZM-13 176H13V190H-13Z"
          :fill="paint('bronze')"
          stroke="#5d3541"
          stroke-width="2"
        />
        <path
          d="M-18 4H18M-12 17H12M-9 24H9M-9 169H9M-13 176H13M-16 190H16"
          stroke="#c58a57"
          stroke-width="3"
        />
        <path d="M-17 194H17V199H-17Z" fill="#3f3444" stroke="#79513c" stroke-width="2" />
      </g>
      <path d="M236 158V77Q273 -5 311 77V158Z" stroke="#946853" fill="#132537" stroke-width="2" />
      <path d="M242 151V78Q273 9 305 78V151Z" stroke="#855846" fill="#30263d" />
      <path
        d="M244 79L274 53L303 79M244 98L274 72L303 98M244 117L274 91L303 117M244 136L274 110L303 136"
        stroke="#7e5151"
        fill="none"
      />
      <g transform="translate(274 85)">
        <circle r="58" :fill="paint('shine')" class="mm-wall-flicker" />
        <path d="M0 -32V37L-5 27H5L0 41" stroke="#b27445" fill="#925135" stroke-width="3" />
        <path d="M-11 -16H11L8 14L0 23L-8 14Z" fill="#f6b25a" stroke="#955240" stroke-width="2" />
        <path d="M-6 -14H6L4 11L0 18L-4 11Z" fill="#fff5bd" />
        <path
          d="M-14 -16Q-5 -22 0 -26Q6 -22 14 -16ZM-8 15H8L0 22Z"
          fill="#b77542"
          stroke="#f7ba6e"
          stroke-width="1.5"
        />
      </g>
      <g transform="translate(16 220)">
        <path
          d="M22 -6Q8 -46 -24 -42Q-2 -37 22 -6M22 -10Q-7 -79 6 -98Q34 -76 22 -10M20 -10Q28 -74 74 -81Q39 -54 20 -10M20 -11Q45 -43 88 -33Q45 -31 20 -11M20 -13Q43 -69 28 -102Q20 -66 20 -13"
          stroke="#284459"
          stroke-width="4"
          fill="#265558"
        />
        <path d="M3 -14H47L39 20H12Z" fill="#744140" stroke="#212638" stroke-width="2" />
        <path d="M0 -15H50M5 -7H45" stroke="#d8935a" stroke-width="4" />
      </g>
    </g>
    <path d="M0 0H1000" stroke="#452737" stroke-width="10" />
    <path d="M0 5H1000M0 9H1000" stroke="#ac724d" stroke-width="1.7" />
    <path d="M329 38H374L402 12H598L626 38H671" stroke="#ae764b" fill="none" stroke-width="2" />
    <path d="M340 44H377L406 18H594L621 44H660" stroke="#bf854e" fill="none" />
    <path d="M481 11L500 25L519 11L500 1Z" fill="#874435" stroke="#e8b36a" stroke-width="2" />
    <path d="M493 11L500 18L507 11L500 5Z" fill="#faf1a4" />
  </svg>
</template>

<style scoped>
@media (prefers-reduced-motion: no-preference) {
  .mm-wall-flicker {
    animation: mm-burn 3s ease-in-out infinite alternate;
  }
}
@keyframes mm-burn {
  to {
    opacity: 0.8;
  }
}
</style>
