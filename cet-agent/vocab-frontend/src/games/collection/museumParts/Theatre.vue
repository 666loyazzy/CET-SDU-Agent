<script setup lang="ts">
defineOptions({ name: 'MuseumTheatre' })
import { useId } from 'vue'
import type { StageProps } from '../stageKit'
import Artifact from './Artifact.vue'

const props = defineProps<Pick<StageProps, 'selected' | 'passed' | 'ending'>>()
const id = 'mm-stage-' + useId()
const paint = (name: string) => 'url(#' + id + name + ')'
const delay = (n: number) => ({
  animationDelay: (props.passed ? Math.max(0, props.selected.indexOf(n)) * 0.65 : 0) + 's'
})
</script>

<template>
  <g class="mm-theatre" :class="{ 'mm-finale': passed || ending }">
    <defs>
      <linearGradient :id="id + 'silk'" x2=".1" y2="1">
        <stop stop-color="#713146" /><stop offset=".52" stop-color="#d05651" />
        <stop offset=".9" stop-color="#993143" /><stop offset="1" stop-color="#571d35" />
      </linearGradient>
      <linearGradient :id="id + 'sky'" x1="0" x2="0" y1="0" y2="1">
        <stop stop-color="#142243" /><stop offset=".62" stop-color="#4a7c8f" /><stop
          offset="1"
          stop-color="#fbb976"
        />
      </linearGradient>
      <radialGradient :id="id + 'moon'">
        <stop stop-color="#fffdf0" /><stop offset=".38" stop-color="#ffea9a" stop-opacity=".6" />
        <stop offset="1" stop-color="#ffcf7d" stop-opacity="0" />
      </radialGradient>
    </defs>
    <rect
      x="280"
      y="8"
      width="440"
      height="194"
      :fill="paint('sky')"
      stroke="#bd764c"
      stroke-width="4"
    />
    <circle
      v-for="n in 53"
      :key="n"
      :cx="282 + ((n * 59) % 436)"
      :cy="21 + ((n * 83) % 87)"
      :r="0.5 + (n % 3) * 0.48"
      fill="#ffe59d"
    />
    <g :key="passed ? 'show' : 'preview'">
      <g v-if="selected.includes(2) || ending" class="mm-moon" :style="delay(2)">
        <circle cx="483" cy="80" r="96" :fill="paint('moon')" />
        <circle cx="483" cy="80" r="40" fill="#fff8bd" />
        <path d="M514 56A40 40 0 0 1 451 104Q508 122 514 56Z" fill="#f4d684" />
        <path d="M455 65Q463 49 481 47Q465 51 455 65" fill="#fff" />
      </g>
      <path
        d="M280 120L367 70L407 95L430 81L512 127L570 77L592 96L628 61L720 98V161H280Z"
        fill="#4e6e83"
      />
      <path
        d="M280 128L364 105L402 121L420 108L463 131L587 103L617 119L657 87L714 102V169H280Z"
        fill="#315268"
      />
      <path d="M280 148H720V199H280Z" fill="#1a4057" />
      <path
        d="M285 155H420M408 164H537M558 154H665M484 185H705M300 186H411"
        stroke="#63868c"
        stroke-width="2"
      />
      <path
        v-if="selected.includes(2) || ending"
        d="M445 154H521M457 161H509M437 168H529M457 175H511M441 182H520M472 189H498"
        stroke="#eed67f"
        stroke-width="3"
        opacity=".7"
      />
      <path
        d="M282 148H341Q447 49 550 144H720V157H536Q448 69 369 157H282Z"
        fill="#16273d"
        stroke="#e3b776"
        stroke-width="2"
      />
      <path
        d="M339 128Q447 27 550 126M342 128V148M368 108V128M395 89V112M421 80V100M447 77V98M473 81V100M499 91V112M525 108V128M550 124V145"
        fill="none"
        stroke="#1c2338"
        stroke-width="4"
      />
      <g v-if="selected.includes(3) || ending" class="mm-launch" :style="delay(3)">
        <g class="mm-drift">
          <path
            d="M477 153Q485 167 579 154L566 172H495Z"
            fill="#231f34"
            stroke="#fbb960"
            stroke-width="2"
          />
          <path
            d="M475 152L470 145M526 158V98M532 105Q553 117 564 144L532 149ZM521 115L493 148L521 151Z"
            stroke="#201e33"
            fill="#ffe3a0"
            stroke-width="3"
          />
          <path d="M526 98L509 103L525 107Z" fill="#bf4941" />
          <g v-if="passed || ending" class="mm-bunny">
            <path
              d="M490 158Q487 150 493 146Q488 142 490 136Q480 119 486 119Q490 119 495 134Q491 113 498 116Q500 117 500 134Q513 142 501 147Q508 151 505 158Z"
              fill="#fff6d5"
              stroke="#3f2b3d"
              stroke-width="2"
            />
            <circle cx="501" cy="140" r="1.5" fill="#2b1b30" />
          </g>
          <path d="M474 176H578M478 181H511M550 181H583" stroke="#f2cc88" stroke-width="2" />
        </g>
      </g>
      <g v-if="selected.includes(0) || ending" class="mm-bell-cue" :style="delay(0)">
        <path d="M395 58V17" stroke="#ffe195" stroke-width="1.6" />
        <Artifact kind="bell" x="363" y="36" width="64" height="44" :active="!passed" />
      </g>
      <g v-if="selected.includes(1)" class="mm-bird-cue">
        <Artifact kind="bird" x="526" y="42" width="79" height="53" active />
      </g>
    </g>
    <g v-for="side in [0, 1]" :key="side" :transform="side ? 'translate(1000 0) scale(-1 1)' : ''">
      <g :transform="passed || ending ? 'translate(-52 0)' : ''" class="mm-pull">
        <path
          d="M201 2H381Q368 73 334 121Q368 174 376 207Q322 194 249 213Q267 165 285 127Q256 91 201 2Z"
          :fill="paint('silk')"
          stroke="#601d3a"
          stroke-width="3"
        />
        <path
          d="M240 6Q262 70 300 119L286 202M278 8Q292 83 311 121L311 202M323 5Q342 78 318 122L339 200M365 3Q362 77 326 119L360 201"
          fill="none"
          stroke="#611d37"
          stroke-width="10"
          opacity=".7"
        />
        <path
          d="M338 3Q351 65 321 121Q345 165 350 202M257 3Q273 75 307 122Q289 171 298 200M377 3Q376 62 335 121Q357 163 366 204"
          fill="none"
          stroke="#f09566"
          stroke-width="2.8"
        />
        <path
          d="M279 119Q309 135 340 116M280 124Q311 141 341 121"
          fill="none"
          stroke="#f4ba5a"
          stroke-width="4"
        />
        <path d="M339 121V143M344 120V149" stroke="#ffdf8a" stroke-width="2" />
        <path d="M338 137L333 151H343ZM344 146L340 158H350Z" fill="#ffdc80" />
      </g>
      <path
        d="M186 1H500Q489 44 426 30Q357 68 316 33Q260 73 186 1Z"
        :fill="paint('silk')"
        stroke="#edb95d"
        stroke-width="3"
      />
      <path
        d="M231 8Q271 39 314 25Q361 50 422 20Q456 27 488 8"
        fill="none"
        stroke="#76253d"
        stroke-width="7"
      />
      <path d="M310 35L317 48L323 35L317 27Z" fill="#fee187" />
    </g>
    <path d="M208 201H792V214H208Z" fill="#51283b" stroke="#b67347" stroke-width="3" />
    <circle
      v-for="n in 27"
      :key="'light' + n"
      :cx="217 + (n - 1) * 22"
      cy="207"
      r="2.2"
      :fill="passed || ending ? '#fff1a8' : '#e29650'"
    />
    <g
      v-for="n in 17"
      :key="'visitor' + n"
      :transform="'translate(' + (55 + n * 49) + ' ' + (221 + (n % 3) * 3) + ')'"
    >
      <path d="M-25 19Q-23 7 -7 3C-19 -17 19 -17 7 3Q24 8 25 19Z" fill="#0d1428" stroke="#241931" />
      <path
        v-if="n === 8 && (passed || ending)"
        d="M-8 2Q-12 -7 -6 -11Q7 -17 10 -4Q13 5 8 9Q8 -1 3 -3Q-3 -1 -8 2"
        fill="#bdb0a2"
      />
    </g>
    <g v-if="ending" transform="translate(470 195) rotate(8)">
      <path d="M-5 26L0 0" stroke="#eec377" stroke-width="3" />
      <path
        d="M-6 -5C-20 -34 -10 -38 -1 -9C1 -41 14 -36 6 -6Q19 8 1 11Q-21 6 -6 -5Z"
        fill="#ffecad"
        stroke="#8d6446"
        stroke-width="2"
      />
      <circle cx="-4" r="1.4" fill="#613c39" /><circle cx="5" r="1.4" fill="#613c39" />
    </g>
  </g>
</template>

<style scoped>
@media (prefers-reduced-motion: no-preference) {
  .mm-pull {
    transition: transform 0.9s ease;
  }
  .mm-moon {
    animation: mm-rise 0.85s ease-out both;
  }
  .mm-bell-cue {
    animation: mm-chime 0.7s ease both;
    transform-origin: 395px 19px;
  }
  .mm-launch {
    animation: mm-sail 0.9s ease-out both;
  }
  .mm-drift {
    animation: mm-bob 2s infinite alternate ease-in-out;
  }
  .mm-bird-cue {
    animation: mm-fly 1.6s ease-out both;
  }
  .mm-bunny {
    animation: mm-ears 0.6s 1.9s ease-out both;
  }
}
@keyframes mm-rise {
  from {
    transform: translateY(92px);
    opacity: 0;
  }
}
@keyframes mm-chime {
  0% {
    opacity: 0;
  }
  25% {
    transform: rotate(19deg);
  }
  50% {
    transform: rotate(-16deg);
  }
  75% {
    transform: rotate(10deg);
  }
}
@keyframes mm-sail {
  from {
    transform: translateX(-158px);
    opacity: 0;
  }
}
@keyframes mm-bob {
  to {
    transform: translate(4px, 2px);
  }
}
@keyframes mm-fly {
  from {
    transform: translate(70px, 55px);
    opacity: 0;
  }
}
@keyframes mm-ears {
  from {
    opacity: 0;
    transform: translateY(8px);
  }
}
</style>
