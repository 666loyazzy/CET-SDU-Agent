<script setup lang="ts">
import { computed } from 'vue'
import type { StageProps } from '../stageKit'
import OrbitGlyph from './OrbitGlyph.vue'
import { stationPositions, roomWindows } from './coordinates'

const props = defineProps<Pick<StageProps, 'index' | 'selected' | 'book'> & { arrived: boolean }>()
const last = computed(() => props.selected[props.selected.length - 1])
const journey = computed(() =>
  ['-118,0', ...props.selected.map((i) => stationPositions[i].join(','))].join(' ')
)
const parcel = computed(() => (props.book === 'cet4' ? 2 : 0))
const lights = ['#6df1d1', '#ffce7f', '#f5a5b1', '#98ccff']
</script>
<template>
  <g :class="['orb-station', { 'orb-arrived': arrived }]">
    <!-- The open mail hamper and an unidentified parcel. -->
    <g v-if="index === 0">
      <g transform="translate(59 -38) rotate(13)" stroke="#32254f" stroke-width="3">
        <path d="M-44-5Q-34-67 0-60T44-5" stroke="#eea261" stroke-width="6" fill="none" />
        <path d="M-45-9H44V42Q43 54 31 54H-32Q-45 54-45 42Z" fill="#ae575a" />
        <ellipse cy="-5" rx="49" ry="14" fill="#623256" stroke="#ffd488" stroke-width="6" />
        <path d="M-41 4L-34 47H29L41 4Q20 17-41 4" fill="#da7855" stroke="none" />
        <path
          d="M-37 16Q0 25 38 16M-34 32Q0 41 35 32M-24 9l6 37M-6 11v36M14 12v36M30 8l-5 38"
          fill="none"
          stroke="#ffb16a"
        />
        <rect x="-16" y="18" width="32" height="23" rx="3" fill="#fff0bd" />
        <path d="M-15 20 0 30 15 20" fill="none" stroke="#d06055" />
      </g>
      <path
        d="M-90 13Q-2 96 57-30"
        stroke="#ffe8bd"
        stroke-dasharray="3 6"
        stroke-width="2"
        fill="none"
        class="orb-signal"
      />
      <g
        class="orb-aim"
        :style="{
          transform: arrived
            ? 'translate(49px,-54px) scale(.6)'
            : 'translate(-41px,24px) rotate(-10deg)'
        }"
      >
        <OrbitGlyph
          v-if="last !== undefined"
          :index="index"
          :item="last"
          x="-60"
          y="-49"
          width="120"
          height="98"
        />
        <g v-else>
          <path
            d="M-35-11 4-24 38-12V21L0 33-35 21Z"
            fill="#b6a2da"
            stroke="#282758"
            stroke-width="3"
          />
          <path d="M-35-12 1 2V32L-35 21Z" fill="#8373c4" />
          <path
            d="M-18-18 19-6V26M-20 25V-5L21-19"
            stroke="#f5d1ea"
            stroke-width="9"
            fill="none"
            stroke-linecap="butt"
          />
          <circle r="18" fill="#2d265d" stroke="#fff1c2" stroke-width="2" />
          <text y="9" text-anchor="middle" font-size="26" fill="white" font-weight="900">?</text>
        </g>
        <path
          d="M-52-24V-39H-37M37-39H52V-24M52 24V39H37M-37 39H-52V24"
          :stroke="last !== undefined ? '#74ffe0' : '#ffd495'"
          stroke-width="3"
          fill="none"
        />
      </g>
    </g>
    <g v-else-if="index === 1">
      <g transform="rotate(-20)">
        <ellipse
          rx="130"
          ry="54"
          fill="#193064"
          fill-opacity=".42"
          stroke="#96b9ed"
          stroke-dasharray="3 5"
        />
        <ellipse rx="93" ry="33" fill="none" stroke="#92acde" stroke-opacity=".68" />
      </g>
      <polyline :points="journey" fill="none" stroke="#ffac7f" stroke-width="6" />
      <polyline
        :points="journey"
        fill="none"
        stroke="#fff7c9"
        stroke-width="2"
        stroke-dasharray="9 6"
        class="orb-signal"
      />
      <g v-for="(p, i) in stationPositions" :key="i" :transform="'translate(' + p.join(' ') + ')'">
        <circle
          v-if="selected.includes(i)"
          r="33"
          stroke="#fff8d5"
          stroke-width="2"
          fill="#8dfedd"
          fill-opacity=".21"
        />
        <OrbitGlyph
          :index="index"
          :item="i"
          :lit="selected.includes(i)"
          x="-39"
          y="-31"
          width="78"
          height="63"
        />
        <g v-if="selected.includes(i)">
          <circle cx="24" cy="19" r="11" fill="#ffe894" stroke="#433365" stroke-width="2" />
          <text
            x="24"
            y="24"
            fill="#202653"
            text-anchor="middle"
            font-size="14"
            font-weight="900"
            >{{ selected.indexOf(i) + 1 }}</text
          >
        </g>
      </g>
    </g>
    <g v-else-if="index === 2">
      <path d="M-107 43Q-172 90-143 25Z" fill="#f6e3c7" stroke="#393664" stroke-width="2" />
      <path d="M-130 45L-103 15M-137 55V78H-117" stroke="#f3d2b3" stroke-width="6" fill="none" />
      <circle r="5" cx="-103" cy="15" fill="#ffc270" />
      <g
        v-for="i in 4"
        :key="i"
        :transform="'translate(' + (((i - 1) % 2) * 95 - 37) + ' ' + (i > 2 ? 42 : -39) + ')'"
      >
        <rect
          x="-43"
          y="-37"
          width="86"
          height="74"
          rx="14"
          :fill="selected.includes(i - 1) ? '#356375' : '#292d62'"
          :stroke="selected.includes(i - 1) ? '#8effda' : '#9ea6dc'"
          stroke-width="2.5"
        />
        <OrbitGlyph
          :index="index"
          :item="i - 1"
          :lit="selected.includes(i - 1)"
          x="-39"
          y="-35"
          width="78"
          height="63"
        />
        <path
          v-if="selected.includes(i - 1)"
          d="M-31 30h14l4-4 4 6 3-7 4 5h32"
          stroke="#8bffdc"
          fill="none"
          stroke-width="2.5"
          class="orb-signal"
        />
        <circle cx="32" cy="-27" r="3" :fill="selected.includes(i - 1) ? '#75ffd7' : '#7785ad'" />
      </g>
    </g>
    <g v-else-if="index === 3" stroke="#302751" stroke-width="3">
      <path d="M-76 93-58 31H-40L-46 94M76 93 58 31H40L46 94" fill="#bd8190" />
      <path d="M-94 81H93V95H-94Z" fill="#796d9d" />
      <path d="M-69 72H68V84H-69Z" fill="#f5b974" />
      <path d="M-108-22H108V18H-108Z" fill="#61598f" />
      <path
        v-for="n in [-93, -82, 82, 93]"
        :key="n"
        :d="'M' + n + ' -12V10'"
        stroke="#f8cfa5"
        stroke-width="5"
      />
      <circle r="77" fill="#735284" /><circle r="73" fill="#f5ae62" />
      <circle r="69" fill="#ffdfa2" stroke="#f8c87a" />
      <OrbitGlyph
        v-if="last !== undefined"
        :index="index"
        :item="last"
        x="-97"
        y="-79"
        width="194"
        height="158"
        stroke="none"
      />
      <g v-else>
        <circle r="62" fill="#2e325e" />
        <path
          v-for="n in 12"
          :key="n"
          d="M0-54V-48"
          :transform="'rotate(' + n * 30 + ')'"
          stroke="#fff1bb"
          stroke-width="4"
        />
        <text
          y="10"
          text-anchor="middle"
          font-weight="bold"
          font-size="32"
          fill="#ffe3b1"
          stroke="none"
          >08:––</text
        >
      </g>
      <path v-if="arrived" d="M38 31H90V70H38Z" fill="#ed7658" />
      <path v-if="arrived" d="M42 34 64 51 86 34" fill="none" stroke="#fff0bc" />
    </g>
    <g v-else-if="index === 4">
      <path
        d="M-112 63Q-112-88 0-88Q112-88 112 63Z"
        fill="#7db6ee"
        fill-opacity=".25"
        stroke="#b2dafa"
        stroke-width="3"
      />
      <path
        d="M-82-25Q-65-62-25-69M26-61Q51-52 66-32"
        stroke="#daeeff"
        fill="none"
        stroke-width="5"
        opacity=".75"
      />
      <path d="M-115 29H115V60H-115Z" fill="#392c61" />
      <path
        d="M-117 44H117"
        stroke="#fdedc3"
        stroke-dasharray="8 10"
        stroke-width="2"
        class="orb-signal"
      />
      <g v-for="n in 3" :key="n" :transform="'translate(' + (n - 2) * 70 + ' -5)'">
        <rect
          x="-33"
          y="-33"
          width="66"
          height="66"
          rx="7"
          :fill="selected[n - 1] === undefined ? '#23305a' : '#453975'"
          stroke="#a6dff0"
          stroke-dasharray="3 4"
        />
        <OrbitGlyph
          v-if="selected[n - 1] !== undefined"
          :index="index"
          :item="selected[n - 1]"
          x="-39"
          y="-31"
          width="78"
          height="63"
        />
        <text v-else fill="#c0defd" font-size="22" text-anchor="middle" y="8">0{{ n }}</text>
      </g>
      <path d="M-121 58H121L102 84H-102Z" stroke="#302253" fill="#f7c797" stroke-width="3" />
      <path d="M-84 71H82" stroke="#935d72" stroke-width="4" />
      <g
        class="orb-aim"
        :style="{
          transform: 'translate(' + (-107 + selected.length * 58 + (arrived ? 35 : 0)) + 'px,39px)'
        }"
      >
        <rect
          width="41"
          height="14"
          x="-21"
          y="-2"
          rx="5"
          fill="#f0785f"
          stroke="#352959"
          stroke-width="2"
        />
        <circle
          v-for="x in [-13, 12]"
          :key="x"
          :cx="x"
          cy="13"
          r="5"
          fill="#222149"
          stroke="#ffcd88"
          stroke-width="1.8"
        />
        <OrbitGlyph :index="0" :item="parcel" x="-21" y="-30" width="42" height="34" />
      </g>
    </g>
    <g v-else-if="index === 5">
      <path
        d="M-104 65-94-36Q-86-58 0-55Q86-58 94-36L104 65Z"
        fill="#302c64"
        stroke="#9ccff3"
        stroke-width="3"
      />
      <ellipse rx="98" ry="14" cy="-46" fill="#6f85ba" stroke="#b8d6ad" stroke-width="2" />
      <path d="M-94-48-79-67H79L94-48" fill="#826599" stroke="#fadab5" stroke-width="3" />
      <circle v-for="n in 7" :key="n" :cx="(n - 4) * 23" cy="-58" r="3.5" fill="#fff3b2" />
      <g v-for="n in [0, 1]" :key="n" :transform="'translate(' + (n * 78 - 39) + ' 11)'">
        <path d="M-17-56-37 38H38L17-56Z" fill="#ffeebc" opacity=".19" />
        <ellipse rx="38" ry="8" cy="40" fill="#5c7aa6" stroke="#c4f2ed" stroke-width="3" />
        <rect
          x="-25"
          y="-35"
          width="50"
          height="67"
          rx="6"
          stroke="#fff5c3"
          stroke-dasharray="4 6"
          fill="#303868"
        />
        <OrbitGlyph
          v-if="selected[n] !== undefined"
          :index="index"
          :item="selected[n]"
          x="-49"
          y="-40"
          width="98"
          height="80"
        />
        <path
          v-else
          d="M-12 6V-5M-5 15V-17M2 6V-8M9 9V-10M16 3V-3"
          stroke="#a3d5ee"
          stroke-width="4"
        />
      </g>
      <path d="M-113 59H113L98 82H-98Z" fill="#a96985" stroke="#322456" stroke-width="3" />
      <path d="M-90 69H90" :stroke="arrived ? '#8effd4' : '#ffdc9c'" stroke-width="4" />
    </g>

    <g v-else-if="index === 6">
      <rect
        x="-112"
        y="-72"
        width="224"
        height="153"
        rx="23"
        fill="#91668d"
        stroke="#302247"
        stroke-width="4"
      />
      <rect
        x="-112"
        y="-79"
        width="224"
        height="147"
        rx="21"
        fill="#f0d1a4"
        stroke="#302247"
        stroke-width="3"
      />
      <rect
        x="-102"
        y="-69"
        width="204"
        height="95"
        rx="16"
        fill="#262850"
        :stroke="last === undefined ? '#aca3ba' : lights[last]"
        stroke-width="5"
      />
      <path d="M-75-21H75V14H-75Z" stroke="#9a9fca" stroke-width="2" fill="none" />
      <g v-for="i in [-1, 1]" :key="i" :transform="'translate(' + i * 48 + ' -23)'">
        <circle
          r="34"
          :fill="last === undefined ? '#a6aece' : lights[last]"
          stroke="#1d214c"
          stroke-width="3"
        />
        <g :class="{ 'orb-reel': last !== undefined }">
          <circle
            r="21"
            stroke="#474570"
            fill="#37365c"
            stroke-dasharray="9 10"
            stroke-width="10"
          />
          <path
            v-for="n in 6"
            :key="n"
            d="M0-8V-29"
            :transform="'rotate(' + n * 60 + ')'"
            :stroke="last === undefined ? '#a6aece' : lights[last]"
            stroke-width="5"
          />
          <circle r="6" fill="#f6efcc" />
        </g>
      </g>
      <path d="M-11-19H11" stroke="#ff9584" stroke-width="2.5" />
      <rect x="-88" y="33" width="126" height="26" rx="5" fill="#262c5b" />
      <path
        v-for="n in 27"
        :key="n"
        :d="'M' + (-88 + n * 4.5) + ' 48v-' + (last === undefined ? 3 : ((n * 7 + last) % 14) + 3)"
        :stroke="n > 22 ? '#ff9775' : '#84eccf'"
        stroke-width="2"
        :class="{ 'orb-bars': last !== undefined }"
        :style="{ animationDelay: -n * 0.11 + 's' }"
      />
      <circle
        v-for="n in 3"
        :key="n"
        :cx="36 + n * 16"
        cy="45"
        r="6"
        :fill="n < 3 || arrived ? '#ffe386' : '#9e6583'"
        stroke="#905f7c"
        stroke-width="1.8"
      />
    </g>
    <g v-else-if="index === 7" transform="rotate(-8)">
      <rect
        x="-114"
        y="-66"
        width="228"
        height="141"
        rx="9"
        fill="#ae5069"
        stroke="#302255"
        stroke-width="3"
      />
      <rect
        x="-114"
        y="-72"
        width="228"
        height="141"
        rx="9"
        fill="#ffedc2"
        stroke="#342652"
        stroke-width="3"
      />
      <rect
        x="-106"
        y="-64"
        width="212"
        height="125"
        rx="4"
        fill="none"
        stroke="#dd7665"
        stroke-width="6"
        stroke-dasharray="12 12"
      />
      <path d="M-83 3H9M-83 17H-5M-83 31H-19" stroke="#a27683" stroke-width="5" />
      <circle cx="-67" cy="-28" r="18" fill="#e57766" />
      <path d="M-79-33Q-63-3-53-40M-65-38v6m-4-3h8" fill="none" stroke="#ffdda1" stroke-width="3" />
      <g v-for="n in [0, 1]" :key="n" :transform="'translate(' + (n * 67 - 8) + ' -27)'">
        <rect
          x="-31"
          y="-23"
          width="62"
          height="46"
          rx="4"
          fill="#f2d9b0"
          stroke="#b87770"
          stroke-width="2"
          stroke-dasharray="3 4"
        />
        <OrbitGlyph
          v-if="selected[n] !== undefined"
          :index="index"
          :item="selected[n]"
          x="-43"
          y="-35"
          width="86"
          height="70"
        />
      </g>
      <g
        v-if="arrived"
        class="orb-postmark"
        fill="none"
        stroke="#405b84"
        stroke-width="3"
        opacity=".88"
      >
        <circle r="33" cx="48" cy="8" /><circle r="26" cx="48" cy="8" />
        <path d="M35 10 46 20 62-2M15 8Q0 0-13 8T-45 8M15 17Q0 9-13 17T-45 17" />
      </g>
    </g>
    <g v-else-if="index === 8">
      <path
        d="M-24-61Q0-96 24-61M0-70V-96M-66-41V-73M66-41V-73"
        fill="none"
        stroke="#efc9ad"
        stroke-width="5"
      />
      <circle cx="0" cy="-95" r="5" fill="#ff8f89" />
      <path
        d="M-85 80-76-45Q-70-66-48-66H48Q70-66 76-45L85 80Z"
        fill="#9b94be"
        stroke="#2b2751"
        stroke-width="4"
      />
      <path d="M-82-46H82M-93 70H93M-98 82H98" stroke="#f1d2b3" stroke-width="8" />
      <g
        v-for="(i, n) in roomWindows"
        :key="i"
        :transform="'translate(' + (n % 2 ? 36 : -36) + ' ' + (n < 2 ? -14 : 35) + ')'"
      >
        <rect
          x="-31"
          y="-21"
          width="62"
          height="42"
          rx="9"
          stroke="#5c5787"
          stroke-width="4"
          :fill="last === i ? '#ffdc85' : '#2a335f'"
        />
        <path
          d="M-25-16H-12Q-13-7-21-4L-15 18H-26ZM25-16H12Q13-7 21-4L15 18H26Z"
          :fill="last === i ? '#f29279' : '#455086'"
        />
        <path v-if="last !== i" d="M-10-5l9-8m-3 10 6-5" stroke="#6574a7" stroke-width="3" />
        <g v-else>
          <rect x="-6" y="3" width="12" height="15" fill="#f07362" />
          <path d="M1-13Q13 0 0 1Q-11-2 1-13" fill="#fff6d8" stroke="#ff9661" />
          <path
            v-if="arrived"
            d="M11 16 10 6 16-2M16-2l1-6m-1 6-5-5m5 5 6-4"
            fill="none"
            stroke="#8f5955"
            stroke-width="3"
          />
        </g>
      </g>
      <g font-size="11" font-weight="bold" text-anchor="middle" fill="#292154"
        ><text x="-35" y="-51">W</text><text x="35" y="-51">E</text></g
      >
    </g>
    <g v-else>
      <!-- Nora and the three-track music box. -->
      <g transform="translate(57 0)" stroke="#38274f" stroke-width="3">
        <circle cx="28" cy="-46" r="23" fill="#5a3c59" />
        <path d="M-42 71Q-49 21-24 9H21Q49 12 43 71Z" fill="#f28067" />
        <path d="M-27 14Q-6 47 20 14L10 2H-13Z" fill="#ffdeac" />
        <circle r="43" cy="-20" fill="#65405a" />
        <path d="M-35-29Q-10-30 1-45Q10-24 29-24Q31 12 0 14Q-39 12-35-29Z" fill="#f4ac82" />
        <path v-if="arrived" d="M-28-11q5-9 10 0M3-11q5-9 10 0M-15-4h15Q-9 12-15-4Z" fill="none" />
        <path v-else d="M-24-16v5M8-16v5M-14-4q5 5 11 0" fill="none" />
        <path d="M-30-6h4m37 0h5" stroke="#eb746a" stroke-width="4" />
        <path d="M11-49h16m-8-8v16" stroke="#ffd36f" stroke-width="5" />
      </g>
      <path d="M-170 68H141V85H-170Z" fill="#bb7781" stroke="#3c2c54" stroke-width="3" />
      <g transform="translate(-104 0)">
        <path d="M-32 32H32V68H-32Z" fill="#f2b47b" stroke="#4d3154" stroke-width="2" />
        <path d="M-34 29Q-2 20 34 29V43Q22 51 15 40Q4 55-8 40Q-20 50-34 42Z" fill="#fff0c5" />
        <path d="M0 24V5" stroke="#ff9892" stroke-width="7" />
        <path
          v-if="!arrived"
          d="M0-14Q-13 0 0 1Q11-2 0-14"
          fill="#ffce6b"
          stroke="#ffecaa"
          stroke-width="2"
        />
        <path
          v-else
          d="M0 1q-12-9 0-17t0-19"
          fill="none"
          stroke="#fff1d0"
          opacity=".7"
          stroke-width="2"
        />
      </g>
      <g transform="translate(0 23)" stroke="#372858" stroke-width="3">
        <rect x="-56" y="-8" width="112" height="54" rx="6" fill="#f49c6d" />
        <rect
          x="-61"
          y="-16"
          width="122"
          height="17"
          rx="6"
          :fill="parcel === 0 ? '#ffcb61' : '#dbecff'"
          class="orb-lid"
        />
        <g v-for="n in 3" :key="n" :transform="'translate(' + (n - 2) * 34 + ' 22)'">
          <circle r="14" fill="#604971" stroke="#ffcf80" />
          <path
            v-if="arrived && !selected.length"
            d="M-6 0h12m-6-6V6"
            stroke="#ffea97"
            stroke-width="4"
          />
          <OrbitGlyph
            v-if="selected[n - 1] !== undefined"
            :index="index"
            :item="selected[n - 1]"
            x="-19"
            y="-16"
            width="38"
            height="32"
            stroke="none"
          />
        </g>
      </g>
      <g v-if="arrived" class="orb-melody">
        <path
          v-for="n in 10"
          :key="n"
          :d="'M' + (n * 13 - 153) + ' ' + (-58 + ((n * 19) % 47)) + 'l-5 11'"
          stroke="#85dcff"
          stroke-width="3"
        />
        <g
          v-for="n in 3"
          :key="n"
          :transform="'translate(' + (n * 50 - 190) + ' ' + (-73 + (n % 2) * 12) + ')'"
          :fill="lights[n]"
          ><ellipse rx="7" ry="5" /><path
            d="M5 1V-21L16-18"
            fill="none"
            :stroke="lights[n]"
            stroke-width="4"
        /></g>
      </g>
    </g>
  </g>
</template>
<style scoped>
.orb-aim,
.orb-lid {
  transition: transform 0.65s ease-in-out;
}
.orb-reel {
  animation: orb-rotate 4s linear infinite;
}
.orb-bars {
  transform-box: fill-box;
  transform-origin: bottom;
  animation: orb-bounce 0.56s ease-in-out alternate infinite;
}
.orb-signal {
  animation: orb-scan 6s linear infinite;
}
.orb-arrived .orb-lid {
  transform: translate(-18px, -17px) rotate(10deg) scaleX(0.87);
}
.orb-arrived {
  filter: drop-shadow(0 0 6px #85f7db66);
}
.orb-postmark {
  transform-origin: 48px 8px;
  animation: orb-imprint 0.38s ease-in-out;
}
.orb-melody {
  animation: orb-rain 2s ease-in-out alternate infinite;
}
@keyframes orb-rotate {
  to {
    transform: rotate(360deg);
  }
}
@keyframes orb-scan {
  to {
    stroke-dashoffset: -126;
  }
}
@keyframes orb-bounce {
  to {
    transform: scaleY(0.35);
  }
}
@keyframes orb-imprint {
  from {
    transform: scale(1.65);
    opacity: 0.1;
  }
}
@keyframes orb-rain {
  from {
    transform: translateY(-8px);
  }
  to {
    transform: translateY(7px);
  }
}
@media (prefers-reduced-motion: reduce) {
  .orb-station * {
    animation: none;
    transition: none;
  }
}
</style>
