<script setup lang="ts">
import { computed, useId } from 'vue'
import type { StageProps } from '../stageKit'
import OrbitShip from './OrbitShip.vue'
import OrbitStation from './OrbitStation.vue'
import { stationPositions } from './coordinates'

const props = defineProps<Pick<StageProps, 'index' | 'passed' | 'ending' | 'selected' | 'book'>>()
const prefix = 'orb-' + useId() + '-'
const fill = (name: string) => 'url(#' + prefix + name + ')'
const success = computed(() => props.passed || props.ending)
// A stable star field keeps the sky still while the console updates.
const stars = Array.from({ length: 103 }, (_, i) => ({
  x: (193 * i + 73 * i * i + 155) % 1013,
  y: (i * 53 + 23 * (i % 13)) % 234,
  r: ((i % 5) + 2) / 5
}))
const dusk = computed(
  () =>
    [
      '#ae629d',
      '#426eaa',
      '#617eb4',
      '#ad6f83',
      '#d57b9b',
      '#935eac',
      '#3f979c',
      '#bc6484',
      '#5b68ad',
      '#c67196'
    ][props.index]
)
const stationX = computed(() => (props.index === 9 ? 548 : 570))
const lastStop = computed(() =>
  props.index === 1 ? stationPositions[props.selected[props.selected.length - 1]] : undefined
)
const ship = computed(() => {
  if (lastStop.value)
    return [stationX.value + lastStop.value[0] - 22, lastStop.value[1] + 77, 0.35, -12]
  if (props.index === 9) return [355, 164, 0.46, -12]
  const y = [120, 123, 95, 133, 97, 125, 116, 125, 85][props.index]
  return [success.value ? 385 : 374, y, props.index === 0 ? 0.95 : 0.78, success.value ? 0 : -8]
})
</script>
<template>
  <svg
    class="orb-scene"
    :class="{ 'orb-done': success }"
    viewBox="0 0 1000 240"
    preserveAspectRatio="xMidYMid slice"
    aria-hidden="true"
    stroke-linejoin="round"
    stroke-linecap="round"
  >
    <defs>
      <linearGradient :id="prefix + 'sky'" x1="0%" y1="0%" x2="20%" y2="100%">
        <stop stop-color="#0d1339" />
        <stop offset=".42" stop-color="#25245c" />
        <stop offset=".82" :stop-color="dusk" />
        <stop offset="1" stop-color="#ffac7b" />
      </linearGradient>
      <radialGradient :id="prefix + 'light'">
        <stop stop-color="#ffe49f" stop-opacity=".56" />
        <stop offset="1" stop-color="#f392a0" stop-opacity="0" />
      </radialGradient>
      <linearGradient :id="prefix + 'dust'" x1="0%" y1="0%" x2="80%" y2="50%">
        <stop stop-color="#846bee" stop-opacity="0" />
        <stop offset=".42" stop-color="#9393ff" stop-opacity=".22" />
        <stop offset="1" stop-color="#c9bcff" stop-opacity="0" />
      </linearGradient>
      <radialGradient :id="prefix + 'ocean'" cx=".27" cy=".24" r=".76">
        <stop stop-color="#8cdded" />
        <stop offset=".62" stop-color="#3d7bd1" />
        <stop offset="1" stop-color="#4c438f" />
      </radialGradient>
      <radialGradient :id="prefix + 'moon'" cx=".48" cy="-.04" r=".67">
        <stop stop-color="#f9d4bd" />
        <stop offset=".3" stop-color="#dbb1b9" />
        <stop offset=".65" stop-color="#8979ad" />
        <stop offset="1" stop-color="#504a8c" />
      </radialGradient>
      <path :id="prefix + 'star'" d="M0 -10Q1-1 8 0Q1 1 0 10Q-1 1-8 0Q-1-1 0-10Z" fill="#ffecaa" />
      <g :id="prefix + 'crater'">
        <ellipse rx="35" ry="8" fill="#fcd6b4" />
        <ellipse cy="-2" rx="36" ry="8" fill="#9c7094" />
        <ellipse cx="4" rx="30" ry="6" fill="#ce99ac" />
        <path d="M-35 5Q-15 14 26 8" fill="none" stroke="#835e95" stroke-width="2" />
      </g>
    </defs>
    <path d="M0 0H1000V240H0Z" :fill="fill('sky')" />
    <path d="M0 232Q164 96 457 79T862-15H1035V50Q859 126 506 120T0 258" :fill="fill('dust')" />
    <ellipse cx="717" cy="212" rx="295" ry="173" :fill="fill('light')" />
    <circle
      v-for="(s, n) in stars"
      :key="n"
      :cx="s.x"
      :cy="s.y"
      :r="s.r"
      :opacity="n % 3 === 0 ? 0.45 : 0.83"
      fill="#fff2f5"
    />
    <use
      v-for="(s, i) in [
        [96, 40],
        [267, 123],
        [345, 39],
        [467, 53],
        [720, 24],
        [917, 148],
        [801, 87],
        [109, 156]
      ]"
      :key="i"
      :href="'#' + prefix + 'star'"
      :x="s[0]"
      :y="s[1]"
      class="orb-twinkle"
      :style="{ animationDelay: -i * 0.48 + 's' }"
    />
    <g stroke="#b8c6fe" fill="none">
      <path d="M-50 226Q236 12 519 68T1060 40" opacity=".34" />
      <path
        d="M-50 235Q248 21 519 78T1060 52"
        opacity=".38"
        stroke-dasharray="3 7"
        class="orb-trace"
      />
      <path d="M75 -21Q486 243 1005 189" opacity=".4" />
      <path d="M228 65l82-37m372 57 89-36" opacity=".36" stroke-width="2" />
      <path d="M228 65l23-10m431 30 28-11" stroke="#fff6cc" stroke-width="3" />
    </g>
    <!-- The globe and near lunar horizon are allowed to bleed beyond the viewport. -->
    <g :transform="'translate(' + (176 + index * 7) + ' ' + (87 - index * 3) + ') rotate(-20)'">
      <circle r="75" fill="#709aea" opacity=".09" />
      <circle r="66" fill="#71cdf4" opacity=".16" />
      <circle r="58" :fill="fill('ocean')" stroke="#9de9f8" stroke-width="2" />
      <path
        fill="#83c1ad"
        d="M-54-16Q-43-49-16-53L-8-44 7-39 2-29-1-20-20-25-29-15-28-1-39 6-44-4ZM-30 5-24-4-16 2 0 5 7 20-11 30-22 45-25 34-19 25ZM12-54Q37-44 48-26L31-23 21-5 13-6 8-19 18-36Z"
      />
      <g stroke="#d9fcf5" opacity=".77" fill="none">
        <path d="M-46-28h24m-6 5h24M-30 15h16m22-19h16m-3 4h24" stroke-width="4" />
        <path d="M-38-32h23M-53-7h17m27 29h23m-17 3h27M42 9h9" stroke-width="2" />
      </g>
      <path d="M15-55A57 57 0 1 1 -40 41Q49 46 15-55" fill="#32235d" opacity=".44" />
      <path d="M-56-6Q-46-56-3-57" stroke="#d3f9fb" fill="none" stroke-width="3" />
    </g>
    <g transform="translate(833 76) rotate(16)">
      <path d="M-54 0H54" stroke="#bdcffd" stroke-width="5" />
      <g v-for="i in [-1, 1]" :key="i" :transform="'scale(' + i + ' 1)'">
        <rect
          x="18"
          y="-12"
          width="42"
          height="24"
          fill="#4651a3"
          stroke="#a3bbfa"
          stroke-width="2"
        />
        <path d="M32-12V12M46-12V12M18 0H60" stroke="#9fbbfd" />
      </g>
      <rect x="-13" y="-15" width="26" height="30" rx="6" fill="#f8cd99" />
      <path d="M-9-12H9M-9 12H9M0-14V-29" stroke="#fff7d5" stroke-width="3" />
      <circle cy="-28" r="3" fill="#ff9a78" />
      <path d="M-6 0H6M-6 6H6" stroke="#724f83" stroke-width="3" />
      <path
        d="M-9-36Q0-44 9-36M-15-42Q0-55 15-42"
        class="orb-twinkle"
        stroke="#9fe8ff"
        fill="none"
        stroke-width="2"
      />
    </g>
    <g :transform="'translate(0 ' + (index >= 8 ? -19 : 0) + ')'">
      <ellipse
        cx="514"
        cy="402"
        rx="697"
        ry="209"
        :fill="fill('moon')"
        stroke="#ffdaad"
        stroke-width="4"
      />
      <path
        d="M-20 282Q168 201 254 225L320 240Q112 255 0 293M704 206Q758 215 814 215L950 260H645Q677 229 802 234Z"
        fill="#9d7aa9"
      />
      <use :href="'#' + prefix + 'crater'" transform="translate(345 219) rotate(-4)" />
      <use :href="'#' + prefix + 'crater'" transform="translate(454 239) scale(1.7 .95)" />
      <use :href="'#' + prefix + 'crater'" transform="translate(677 224) rotate(6) scale(.67)" />
      <use :href="'#' + prefix + 'crater'" transform="translate(228 241) rotate(-8) scale(1.3)" />
      <path
        d="M382 212l13-1m178 5h21m12 4h8m-316 9h10m440 0h15"
        stroke="#ebc7bc"
        stroke-width="3"
      />
    </g>
    <g :transform="'translate(' + stationX + ' 111)'">
      <OrbitStation :index="index" :selected="selected" :arrived="success" :book="book" />
    </g>
    <g
      :style="{
        transform:
          'translate(' +
          ship[0] +
          'px,' +
          ship[1] +
          'px) scale(' +
          ship[2] +
          ') rotate(' +
          ship[3] +
          'deg)'
      }"
      class="orb-flight"
    >
      <g class="orb-hover"><OrbitShip :arrived="success" /></g>
    </g>
    <!-- Nora sends her recorded reply back to Earth. -->
    <g v-if="ending" class="orb-reply" transform="translate(367 68) rotate(-13)">
      <path d="M-30-19H30V19H-30Z" fill="#fff3d5" stroke="#423563" stroke-width="2" />
      <path
        d="M-29-18 0 3 29-18M-29 18-8-2M29 18 8-2"
        fill="none"
        stroke="#d98e78"
        stroke-width="2"
      />
      <path
        d="M0 12Q-18-2-9-7Q-4-10 0-4Q6-10 10-6Q17 1 0 12Z"
        fill="#ee7268"
        stroke="#af4a62"
        stroke-width="1.5"
      />
      <path d="M37-6H61M44 0H73M37 6H53" stroke="#ffda92" stroke-width="3" />
    </g>
    <g v-if="success" class="orb-celebrate">
      <use
        v-for="(p, i) in [
          [429, 39],
          [512, 22],
          [659, 174],
          [636, 45],
          [485, 168],
          [307, 100],
          [374, 43],
          [686, 108]
        ]"
        :key="i"
        :href="'#' + prefix + 'star'"
        :x="p[0]"
        :y="p[1]"
        class="orb-twinkle"
        :style="{ animationDelay: -i * 0.54 + 's' }"
      />
    </g>
    <!-- Curved porthole with inset rivets. -->
    <g stroke="#4d5486" stroke-width="3" fill="#191a41">
      <path d="M-1-5H142Q18 13 43 123T170 252H-1Z M1001-5H858Q982 13 957 123T830 252H1001Z" />
      <path
        d="M7 44Q17 22 47 8M993 44Q983 22 953 8M9 125Q23 191 59 213M991 125Q977 191 941 213"
        stroke="#878fbc"
        fill="none"
      />
      <circle v-for="n in [18, 982]" :key="n" :cx="n" cy="80" r="4" fill="#6df6dd" />
    </g>
    <path
      d="M0 240V210h81l39 26h111l12 8M1000 240V210h-81l-39 26H769l-12 8"
      fill="#23224c"
      stroke="#848ac3"
      stroke-width="3"
    />
    <path d="M8 220h18m8 0h9m911 0h16m10 0h10" stroke="#fbb47e" stroke-width="4" />
  </svg>
</template>
<style scoped>
.orb-scene {
  width: 100%;
  height: 100%;
  display: block;
  background: #171640;
}
.orb-flight {
  transition: transform 0.8s cubic-bezier(0.2, 0.78, 0.2, 1);
}
.orb-hover {
  animation: orb-flying 4s ease-in-out infinite alternate;
}
.orb-twinkle {
  animation: orb-blink 2.1s ease-in-out infinite alternate;
}
.orb-trace {
  animation: orb-dashes 28s linear infinite;
}
.orb-celebrate {
  animation: orb-arrive 1s ease-out;
}
.orb-reply {
  animation: orb-reply 1.8s ease-in-out;
}
@keyframes orb-reply {
  from {
    transform: translate(557px, 127px) rotate(12deg) scale(0.25);
    opacity: 0;
  }
  50% {
    transform: translate(435px, 49px) rotate(-19deg);
    opacity: 1;
  }
  to {
    transform: translate(367px, 68px) rotate(-13deg);
  }
}
@keyframes orb-flying {
  from {
    transform: translateY(4px);
  }
  to {
    transform: translateY(-6px);
  }
}
@keyframes orb-blink {
  to {
    opacity: 0.23;
  }
}
@keyframes orb-dashes {
  to {
    stroke-dashoffset: -300;
  }
}
@keyframes orb-arrive {
  from {
    transform: translateY(26px);
    opacity: 0;
  }
}
@media (prefers-reduced-motion: reduce) {
  .orb-scene * {
    animation: none;
    transition: none;
  }
}
</style>
