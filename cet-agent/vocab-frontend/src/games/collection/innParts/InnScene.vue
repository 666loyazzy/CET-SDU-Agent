<script setup lang="ts">
import { computed, useId } from 'vue'
import type { StageProps } from '../stageKit'
import InnToken from './InnToken.vue'

const props = defineProps<Pick<StageProps, 'index' | 'selected' | 'passed' | 'ending'>>()
const palettes = [
  ['#526694', '#f48b85', '#ffe4a3', '#ffebbe', '#b26073'],
  ['#202749', '#694a7b', '#fa9a79', '#efbbb0', '#573958'],
  ['#101f3c', '#384776', '#bb87a3', '#b3aed1', '#352c50'],
  ['#31567e', '#c0849e', '#ffd299', '#ffdabe', '#7b4c6c'],
  ['#4995b2', '#ffc393', '#fff1bb', '#fff6d9', '#ce8274']
]
const scenes = [
  '晚霞中，旅舍的前台站着画师和两只纸鸟',
  '月光洒在红伞上，一只升降篮悬在露台边',
  '星空下的零号房和厨房的四瓶香气',
  '屋顶检票亭，旅客簿旁是一张沾着颜料的登乘牌',
  '晨光照上起飞台，热气球等待放飞'
]
const results = [
  '艾拉收下钥匙，第二只纸鸟钻进红伞',
  '升降篮送到伞旁，飘出一张早餐券',
  '零号房的门亮了，纸鸟衔出一张登乘牌',
  '第二位客人登记完毕，晨风吹开窗帘',
  '纸鸟为热气球领航，艾拉和晨风飞过云层'
]
const palette = computed(() => palettes[props.ending ? 4 : props.index])
const labels = computed(() =>
  props.ending ? '两只纸鸟捎回艾拉的云海明信片' : (props.passed ? results : scenes)[props.index]
)
const prefix = 'cloudinn-' + useId().replace(/[^a-z0-9-]/gi, '') + '-'
const link = (name: string) => '#' + prefix + name
const paint = (name: string) => 'url(' + link(name) + ')'
const scents = ['#ffb74f', '#61ebd2', '#f8a77b', '#9bec9d']
const birdFlight = computed(() => props.passed || props.selected.includes(2))
</script>

<template>
  <!-- Keep all interactive subjects within the central 510 units for a narrow phone. -->
  <svg
    class="cloudinn-sky"
    viewBox="0 0 1200 300"
    preserveAspectRatio="xMidYMid slice"
    role="img"
    :aria-label="labels"
    stroke-linecap="round"
    stroke-linejoin="round"
    :data-chapter="ending ? 'postcard' : index"
  >
    <defs>
      <linearGradient :id="prefix + 'sky'" x2="0" y2="1">
        <stop :stop-color="palette[0]" />
        <stop offset=".58" :stop-color="palette[1]" />
        <stop offset="1" :stop-color="palette[2]" />
      </linearGradient>
      <radialGradient :id="prefix + 'sun'">
        <stop stop-color="#fff9cc" stop-opacity=".97" />
        <stop offset=".4" stop-color="#ffcd83" stop-opacity=".54" />
        <stop offset="1" stop-color="#ffbf70" stop-opacity="0" />
      </radialGradient>
      <linearGradient :id="prefix + 'mist'" x2="0" y2="1">
        <stop :stop-color="palette[3]" />
        <stop offset=".92" :stop-color="palette[4]" />
      </linearGradient>
      <linearGradient :id="prefix + 'rose'" x2=".4" y2="1">
        <stop stop-color="#ffa05a" />
        <stop offset=".55" stop-color="#e34e46" />
        <stop offset="1" stop-color="#8d314b" />
      </linearGradient>
      <linearGradient :id="prefix + 'deck'" x2="0" y2="1">
        <stop stop-color="#ffca7a" />
        <stop offset=".15" stop-color="#cc7442" />
        <stop offset="1" stop-color="#693545" />
      </linearGradient>
      <linearGradient :id="prefix + 'door'" x2="0" y2="1">
        <stop stop-color="#4f8a89" />
        <stop offset="1" stop-color="#153954" />
      </linearGradient>
      <pattern :id="prefix + 'weave'" width="22" height="12" patternUnits="userSpaceOnUse">
        <rect width="22" height="12" fill="#be6d3c" />
        <path d="M1 3h10m3 6h9" stroke="#e89f56" stroke-width="4" />
        <path d="M0 6h22M0 12h22" stroke="#804438" stroke-width="1.6" />
      </pattern>
      <g :id="prefix + 'star'" fill="#fff8cb">
        <path d="M0-10Q1-1 8 0Q1 1 0 10Q-1 1-8 0Q-1-1 0-10" />
      </g>
      <g :id="prefix + 'bank'">
        <path
          d="M0 72Q11 44 48 48Q56 20 88 29Q109-15 165 6Q185 12 190 32Q223 22 235 49Q260 35 277 54Q311 51 323 72Z"
          :fill="paint('mist')"
        />
        <path
          d="M7 63Q21 44 49 51Q61 20 89 33Q119-12 164 8Q184 18 190 34Q221 24 235 52Q262 40 274 55Q298 51 317 69Q282 50 251 64L216 52Q201 37 178 48Q164 22 145 25Q135 3 101 26L87 44Q60 34 46 58Q29 53 7 63Z"
          :fill="palette[3]"
        />
        <path d="M47 68h53m7-8h51m85 10h56" stroke="#ffefb7" opacity=".55" stroke-width="3" />
      </g>
      <g :id="prefix + 'bird'" stroke="#6f3b55" stroke-width="1.9">
        <path d="M-46 1-17 1-31-27 3-11 14 0 25-14 44-5 30-4 21 11 5 22-18 15Z" fill="#fff1c5" />
        <path d="M-46 1-15 9 5 22-16 16Z" fill="#e36b4c" />
        <path d="M-31-27-1 5-17 1Z" fill="#ecb386" />
        <path class="cloudinn-wing" d="M-16 9 9 3 21-29 24 4 5 22Z" fill="#ffe3ad" />
        <path d="m30-4 14-1-11-5Z" fill="#fe9856" />
        <circle cx="27" cy="-8" r="1.5" fill="#431b43" stroke="none" />
        <path d="M-8 10 8 7 5 17Z" stroke="none" fill="#da7572" />
      </g>
      <g :id="prefix + 'pine'">
        <path d="M-4 0V-55H4V0" fill="#824247" />
        <path
          d="M0-99-20-58-12-60-26-34-16-36-33-10 2-15 32-10 15-38 25-34 9-64 17-58Z"
          fill="#143f4e"
        />
        <path
          d="M0-99 1-75-8-65 0-67-7-43 2-46-18-16-33-10-16-36-26-34-12-60-20-58Z"
          fill="#20716c"
        />
        <path d="M0-99 12-70 5-74 1-84M8-62 21-39 12-45" fill="#ffbf68" />
      </g>
      <g :id="prefix + 'window'" stroke="#68364b" stroke-width="3">
        <path d="M-12 0V-27a12 12 0 0 1 24 0V0Z" fill="#ffc666" />
        <path d="M-5-33V-7" stroke="#fff5a3" stroke-width="6" />
        <path d="M0-39V0M-11-23h22M-15 0h30" />
        <path d="M-15 2h30" stroke="#db8551" />
      </g>
      <g :id="prefix + 'ella'" stroke="#512a3f" stroke-width="2.1">
        <path d="M-16-41Q-25-85 6-84Q30-79 22-56Q22-47 30-46Q24-37 5-40Z" fill="#582f42" />
        <path d="M-14-49Q1-54 17-46L24-7H-24Z" :fill="paint('door')" />
        <path d="M-23-9V0h17l4-10m10 0L10 0h18l-5-9" fill="#6d3541" />
        <path d="M15-46Q24-35 29-39L36-33Q27-17 10-35" fill="#45978a" />
        <circle cx="34" cy="-39" r="6" fill="#ffcf9a" />
        <path d="M-10-70Q-4-68 9-78Q12-64 20-65Q21-44 8-46Q-12-46-10-70Z" fill="#ffd6a6" />
        <path d="M-15-51Q-2-43 18-48L17-41Q11-36 4-39L-3-19-12-24-6-39-16-43Z" fill="#ffb14f" />
        <path d="M-38-41-35-64-7-62-9-18-34-21Z" fill="#bf6d43" />
        <path d="M-32-63L-38-82M-24-63L-24-75" stroke="#f6b55b" stroke-width="3" />
        <path d="M-41-91Q-45-81-36-79Q-32-85-41-91" fill="#65ccc2" />
        <path d="M-34-42-11-40M-16-40Q-23-33-14-24" stroke="#ffc55c" stroke-width="3" />
        <path d="M-21-76Q-36-88-12-97Q13-103 22-86L23-81Q1-72-21-76Z" :fill="paint('rose')" />
        <path d="M-5-98Q-9-103-3-105" stroke-width="4" />
        <path d="M-18-86Q-13-92 1-92" stroke="#faac70" stroke-width="3" />
        <path d="M3-62v2m12-3v2m-8 7q2 2 5-1" fill="none" stroke-linecap="round" />
        <circle cx="0" cy="-56" r="3.5" stroke="none" fill="#ef936d" />
      </g>
      <g :id="prefix + 'balloon'" stroke="#754052" stroke-width="2.8">
        <path d="M-34 118-24 171H24L34 118M-12 125V167M12 125V167" fill="none" />
        <path d="M-30 131Q-86 78-72 40Q-58-2 0 0Q58-2 72 40Q86 78 30 131Z" :fill="paint('rose')" />
        <path
          d="M-20 131C-63 75-65 8 0 0C65 8 63 75 20 131Z"
          fill="#fff0b2"
          stroke="#ac5140"
          stroke-width="1.5"
        />
        <path d="M-9 131Q-43 26 0 0Q43 26 9 131Z" :fill="paint('rose')" stroke="none" />
        <path
          d="M-72 65Q-62 84-50 70Q-34 94-20 73Q0 96 20 73Q34 94 50 70Q62 84 72 65"
          fill="none"
          stroke="#9c3c4b"
          stroke-width="6"
        />
        <path
          d="M-72 63Q-62 82-50 68Q-34 92-20 71Q0 94 20 71Q34 92 50 68Q62 82 72 63"
          fill="none"
          stroke="#ffcf6f"
          stroke-width="3.4"
        />
        <path
          d="M-51 70l4 11-4 8-4-8ZM51 70l4 11-4 8-4-8ZM0 82l5 12-5 10-5-10Z"
          fill="#ffc264"
          stroke-width="1.4"
        />
        <path d="M-31 125H31L27 136H-27Z" fill="#f0a845" />
        <path
          d="M-62 34Q-58 23-44 16M-59 45v3M-8 18Q-15 32-13 47"
          stroke-width="5"
          stroke="#ffd3a0"
          fill="none"
          opacity=".8"
        />
        <use :href="link('ella')" transform="translate(-5 184) scale(.41)" />
        <path d="M-25 165H25L20 190H-20Z" :fill="paint('weave')" />
        <rect x="-27" y="162" width="54" height="7" rx="2" fill="#e9a350" />
        <path
          d="M-21 173Q-34 175-26 185H-21Q-15 180-21 173M21 173Q34 175 26 185H21Q15 180 21 173"
          fill="#ffc566"
        />
      </g>
      <g :id="prefix + 'ticket'" stroke="#683649" stroke-width="2.7">
        <path d="M-47-26H47V-7a7 7 0 0 0 0 14V26H-47V7a7 7 0 0 0 0-14Z" fill="#ffdfa0" />
        <path d="M-38-19H38V19H-38Z" fill="#fff3cb" stroke="#c77745" />
        <path d="M-20-18V18" stroke="#bf714c" stroke-dasharray="3 5" />
        <path d="M-5-9h32M-5 0h23M-5 9h28" stroke="#a46354" />
        <ellipse cx="-29" cy="0" rx="5" ry="9" fill="none" />
      </g>
    </defs>
    <rect x="-100" y="-50" width="1400" height="420" :fill="paint('sky')" />
    <g :opacity="index === 4 ? 0.5 : 0.94">
      <g
        v-for="i in 50"
        :key="i"
        :transform="
          'translate(' +
          ((i * 251) % 1188) +
          ' ' +
          ((i * i * 29) % 175) +
          ') scale(' +
          (0.19 + (i % 5) * 0.105) +
          ')'
        "
      >
        <use
          :href="link('star')"
          class="cloudinn-twinkle"
          :style="{ animationDelay: -((i % 13) * 0.36) + 's' }"
        />
      </g>
    </g>
    <g
      :transform="
        [
          'translate(395 139)',
          'translate(629 55)',
          'translate(754 68)',
          'translate(389 125)',
          'translate(702 145)'
        ][index]
      "
    >
      <circle r="157" :fill="paint('sun')" :opacity="index === 1 || index === 2 ? 0.38 : 1" />
      <path
        v-if="index === 1 || index === 2"
        d="M13-28A31 31 0 1 0 30 8A28 28 0 0 1 13-28"
        fill="#fff9cd"
      />
      <circle v-else r="44" fill="#fff3bb" />
    </g>
    <g fill="none" stroke="#ffe6b7" stroke-width="3" opacity=".5">
      <path
        d="M65 76H201m10 0h29M112 69h62m137 63h101m-72 7h148M840 80h98m-41-6h28m36 6h35m56 56h115"
      />
    </g>
    <g class="cloudinn-drift" opacity=".78">
      <use
        v-for="i in 7"
        :key="i"
        :href="link('bank')"
        :transform="
          'translate(' +
          (i * 211 - 373) +
          ' ' +
          (76 + ((i * 53) % 112)) +
          ') scale(' +
          (0.64 + (i % 3) * 0.17) +
          ')'
        "
      />
    </g>
    <path
      d="M-60 244 14 160 65 193 127 111 187 182 222 151 336 222 417 165 560 244 692 155 745 181 803 140 866 197 997 102 1033 152 1090 115 1240 212V320H-60Z"
      :fill="palette[4]"
      opacity=".65"
    />
    <path
      d="m87 162 40-51 40 46-31-17-6 15-7-18ZM945 140l52-38 36 50-36-25-9 17-7-17Z"
      :fill="palette[3]"
      opacity=".76"
    />
    <g>
      <use
        v-for="i in 7"
        :key="i"
        :href="link('bank')"
        :transform="
          'translate(' + (i * 234 - 455) + ' ' + (167 + ((i * 29) % 55)) + ') scale(1.23)'
        "
      />
      <rect x="-60" y="271" width="1350" height="40" :fill="palette[4]" />
    </g>
    <g class="cloudinn-bob" opacity=".85">
      <use :href="link('balloon')" transform="translate(195 28) scale(.41)" />
      <use :href="link('balloon')" transform="translate(966 76) scale(.27)" />
      <use :href="link('balloon')" transform="translate(1040 37) scale(.16)" />
    </g>

    <!-- Arrival. The mirrored windows light up only when a room is assigned. -->
    <g v-if="index === 0">
      <path d="M347 226Q500 192 859 223L784 260 705 268 604 326 486 261Z" fill="#5c4155" />
      <path d="M378 231 472 246 559 289 549 242 650 266 623 305 786 244 840 230Z" fill="#8b5356" />
      <ellipse cx="604" cy="223" rx="256" ry="21" fill="#206465" />
      <ellipse cx="600" cy="217" rx="242" ry="16" fill="#4b9980" />
      <use
        v-for="(x, i) in [394, 428, 460, 748, 793, 816]"
        :key="x"
        :href="link('pine')"
        :transform="'translate(' + x + ' 219) scale(' + (0.64 + ((i * 3) % 5) * 0.14) + ')'"
      />
      <g stroke="#633345" stroke-width="3.3">
        <path d="M458 219V135H747V219Z" fill="#ffc979" />
        <path
          d="M463 211V145H738V210M459 171H747M465 204H742"
          fill="none"
          stroke="#ba6946"
          stroke-width="6"
        />
        <path d="M442 146L480 90H716L763 146Z" :fill="paint('rose')" />
        <path d="M449 137H754m-281-31h252m-261 14h276" stroke="#9f3646" stroke-width="2" />
        <path d="M484 93H710M448 145H756" stroke="#ffb35c" />
        <g v-for="x in [485, 531, 672, 709]" :key="x">
          <path :d="'M' + (x - 12) + ' 134v-17l12-12 12 12v17Z'" fill="#ffcf90" />
          <path
            :d="'M' + (x - 16) + ' 117l16-14 16 14'"
            fill="none"
            stroke="#683940"
            stroke-width="4"
          />
          <path :d="'M' + (x - 5) + ' 123h10v10h-10Z'" fill="#39536b" />
          <use :href="link('window')" :x="x" y="203" />
        </g>
        <path d="M682 220V87H736V220" fill="#ffd18a" />
        <path d="M682 91h54v10h-54" fill="#af6044" />
        <path d="M709 57V12l26 6-26 6" fill="#e8463b" />
        <path d="M672 94Q699 67 709 30Q719 67 746 94Z" :fill="paint('rose')" />
        <path d="M677 89H739M687 79H729" stroke="#ffb858" />
        <g v-for="i in 2" :key="i">
          <use
            :href="link('window')"
            :transform="'translate(709 ' + (105 + i * 46) + ') scale(1.1)'"
          />
        </g>
        <path d="M548 220V99L604 52 657 99V220Z" fill="#ffdc93" />
        <path d="M536 104 604 37 670 104 661 111 604 57 543 111Z" :fill="paint('rose')" />
        <path d="M537 104 605 40 669 104" fill="none" stroke="#ffb966" />
        <path
          d="M554 113V217M652 113V217M552 135H653M604 71V61"
          stroke="#a45344"
          stroke-width="6"
        />
        <circle cx="604" cy="104" r="23" fill="#c77340" />
        <circle cx="604" cy="104" r="18" fill="#fff4c3" />
        <path d="M604 90V104L616 100M589 104h2m13 13v2" fill="none" />
        <path
          d="M573 220V178A31 31 0 0 1 635 178V220Z"
          :fill="passed ? '#ffda85' : paint('door')"
        />
        <path d="M604 150V220M583 176H625M594 198h3M610 198h3" stroke="#ffcd67" />
        <path d="M558 218H649L664 237H541Z" fill="#f5b563" />
        <path d="M554 225h100M547 232h113" stroke="#b9613d" />
        <g v-if="passed" class="cloudinn-pop">
          <circle cx="604" cy="190" r="80" :fill="paint('sun')" stroke="none" />
          <use :href="link('star')" x="604" y="190" />
        </g>
      </g>
      <g v-if="selected.length" class="cloudinn-pop" :key="'room-' + selected[0]">
        <circle :cx="[485, 531, 672, 709][selected[0]]" cy="184" r="43" :fill="paint('sun')" />
        <use :href="link('star')" :x="[485, 531, 672, 709][selected[0]]" y="182" />
      </g>
      <g transform="translate(461 236) scale(1.25)"><use :href="link('ella')" /></g>
      <g v-if="selected.length" class="cloudinn-pop">
        <InnToken :stage="0" :item="selected[0]" x="495" y="146" width="61" height="56" />
      </g>
      <path d="M493 251H817L859 274H450Z" fill="#ffcf87" stroke="#773548" stroke-width="3" />
      <path d="M450 274H859V300H450Z" :fill="paint('deck')" />
      <path
        d="M523 256q-51-11-49-16l85-16-25 32Z"
        fill="#fff1c4"
        stroke="#7e4c42"
        stroke-width="2"
      />
      <path d="m495 240 36-8m-22 13 21-6" stroke="#b47757" stroke-width="2" />
      <use :href="link('bird')" transform="translate(579 236) scale(.98)" />
      <g transform="rotate(12 754 225)" stroke="#623349" stroke-width="3">
        <path d="M757 258V133q0-20-16-14q-7 2-6 11" fill="none" stroke="#7e3f40" stroke-width="9" />
        <path d="M757 258V133q0-20-16-14q-7 2-6 11" fill="none" stroke="#efb258" stroke-width="4" />
        <path d="M731 154Q758 161 780 154L757 265Z" :fill="paint('rose')" />
        <path d="m742 161 15 90 14-91M742 210h26" fill="none" stroke="#fcaf6c" />
      </g>
      <g class="cloudinn-hide" :class="{ 'cloudinn-hidden': passed }">
        <use :href="link('bird')" transform="translate(664 230) rotate(-13) scale(.87)" />
      </g>
    </g>

    <!-- The delivery winch carries the same objects the player picked up. -->
    <g v-else-if="index === 1">
      <g v-for="x in [256, 900]" :key="x" :transform="'translate(' + x + ' 0)'">
        <path d="M0-10H64V305H0Z" fill="#4d2f48" />
        <path d="M11 1V300M23 10V300M53 10V300" stroke="#844454" stroke-width="5" />
        <path
          d="M-7 75H71V90H-7ZM-7 234H71V249H-7Z"
          fill="#be6b48"
          stroke="#653449"
          stroke-width="3"
        />
      </g>
      <path d="M0 238H1200V312H0Z" :fill="paint('deck')" />
      <path d="M0 262H1200M0 283H1200" stroke="#65334a" stroke-width="4" />
      <path
        v-for="i in 13"
        :key="i"
        :d="'M' + (i * 104 - 125) + ' 238l' + (i - 7) * 8 + ' 62'"
        stroke="#8e4343"
        stroke-width="3"
      />
      <path d="M0 0Q151 92 328 15L0 36M1200 0Q1123 68 868 16L1200 26" fill="#321e43" />
      <g stroke="#4d2d47">
        <path d="M333 253V18H555V46H356V253Z" fill="#80434b" stroke-width="5" />
        <path d="M343 246V27H549M354 116 425 44" stroke="#f6ae63" stroke-width="6" fill="none" />
        <circle cx="483" cy="33" r="21" fill="#b9694a" stroke-width="4" />
        <circle cx="483" cy="33" r="9" fill="#ffc566" stroke-width="3" />
        <path d="M347 178L461 29Q475 0 499 17" stroke="#ffbc6b" stroke-width="4" fill="none" />
        <circle cx="346" cy="178" r="27" fill="#9a4f45" stroke-width="4" />
        <path d="M346 178l-29 15" stroke="#ffb960" stroke-width="8" />
      </g>
      <g transform="translate(714 0)">
        <ellipse cx="3" cy="244" rx="124" ry="10" fill="#612c49" opacity=".56" />
        <path d="M0 62V224q0 31 23 14 5-4 4-11" stroke="#582740" stroke-width="12" fill="none" />
        <path d="M0 62V224q0 31 23 14 5-4 4-11" stroke="#efa956" stroke-width="5" fill="none" />
        <path d="M0 69V42" stroke="#46243e" stroke-width="7" />
        <path
          d="M-125 146Q-101 68 0 55Q93 62 125 146Q89 126 62 148Q29 126 0 150Q-32 123-62 148Q-92 127-125 146Z"
          :fill="paint('rose')"
          stroke="#673044"
          stroke-width="4"
        />
        <path
          d="M-61 145Q-61 89 0 55Q-27 96 0 147Q-33 121-61 145ZM61 145Q66 89 0 55Q103 77 124 146Q89 125 61 145Z"
          fill="#ffbe76"
        />
        <path
          d="M-124 146Q-90 127-62 148Q-33 124 0 150Q30 126 62 148Q88 128 123 146"
          fill="none"
          stroke="#ffdb88"
          stroke-width="4"
        />
        <path d="M-122 147v12m60-11v9m124-9v9m60-10v12" stroke="#f5ae5f" stroke-width="4" />
        <circle cy="50" r="7" fill="#ffcb69" stroke="#683448" stroke-width="3" />
        <g class="cloudinn-bob">
          <circle cx="-48" cy="185" r="54" :fill="paint('sun')" />
          <path
            d="M-75 199Q-55 201-71 185Q-72 155-44 163Q-23 168-31 189Q-33 198-25 202Q-47 192-56 200Q-65 204-75 199Z"
            fill="#ffffe0"
          />
          <path d="M-62 177v5m11-5v5" stroke="#492c47" stroke-width="4" />
          <path d="M-66 186h4m12 0h4" stroke="#ef9769" stroke-width="3" />
          <use :href="link('star')" x="-20" y="170" />
        </g>
        <use :href="link('bird')" transform="translate(65 223) scale(-.86 .86)" />
      </g>
      <g class="cloudinn-lift" :class="{ 'cloudinn-raised': passed }">
        <path
          d="M501-69V113L424 201M501 113L578 201"
          fill="none"
          stroke="#ffcb7a"
          stroke-width="4"
        />
        <circle cx="501" cy="111" r="8" fill="#efb755" stroke="#59304c" stroke-width="3" />
        <ellipse
          cx="501"
          cy="206"
          rx="80"
          ry="17"
          fill="#723e41"
          stroke="#ffc878"
          stroke-width="4"
        />
        <InnToken
          v-for="(id, n) in selected"
          :key="id"
          :stage="1"
          :item="id"
          :x="selected.length === 2 ? 423 + n * 70 : 455"
          y="139"
          width="88"
          height="82"
          class="cloudinn-pop"
        />
        <path
          d="M421 200Q497 217 580 200L565 251Q497 268 436 251Z"
          :fill="paint('weave')"
          stroke="#5f3440"
          stroke-width="4"
        />
        <path d="M425 202Q501 217 577 202" stroke="#ffc671" stroke-width="8" fill="none" />
        <path d="M448 210 457 253M553 210 545 253" stroke="#623844" stroke-width="7" />
        <circle cx="501" cy="230" r="14" fill="#ffba50" stroke="#704536" stroke-width="3" />
        <use :href="link('star')" x="501" y="230" />
      </g>
      <g v-if="passed" class="cloudinn-pop">
        <use :href="link('ticket')" transform="translate(599 197) rotate(-23) scale(.82)" />
      </g>
    </g>

    <!-- Room zero has a small serving hatch for a breakfast made of scents. -->
    <g v-else-if="index === 2">
      <g v-for="(x, i) in [202, 304, 896, 998]" :key="x" :transform="'translate(' + x + ' 0)'">
        <path d="M-51-4H51V302H-51" fill="#422b44" />
        <path
          d="M-45 302V75A45 45 0 0 1 45 75V302Z"
          fill="#5e3a4a"
          stroke="#9d5945"
          stroke-width="4"
        />
        <g v-for="j in 3" :key="j" :transform="'translate(0 ' + (j * 74 + 22) + ')'">
          <path d="M-49 0h98v7h-98Z" fill="#ab6846" stroke="#321e38" stroke-width="2" />
          <InnToken :stage="2" :item="(j + i) % 4" x="-48" y="-48" width="55" height="51" />
          <InnToken :stage="2" :item="(j + i + 1) % 4" x="-6" y="-39" width="53" height="43" />
        </g>
      </g>
      <g stroke="#f7bd6d" fill="none" stroke-width="2">
        <path d="M306-4Q460 100 592-7Q738 99 911-8" />
        <path d="M399 38v50m417-51v46M470 40v30m278-33v18" />
      </g>
      <use
        v-for="(x, i) in [399, 470, 748, 816]"
        :key="x"
        :href="link('star')"
        :x="x"
        :y="[89, 72, 56, 84][i]"
      />
      <path
        d="M513 263V98A87 87 0 0 1 687 98V263Z"
        fill="#743b4b"
        stroke="#422743"
        stroke-width="6"
      />
      <path
        d="M525 260V98A75 75 0 0 1 675 98V260Z"
        :fill="passed ? '#ffbf73' : paint('door')"
        stroke="#ffbb65"
        stroke-width="4"
      />
      <path d="M535 234V98A65 65 0 0 1 665 98V234Z" fill="none" stroke="#ac865c" stroke-width="2" />
      <circle cx="600" cy="78" r="32" fill="#633043" stroke="#edbb6b" stroke-width="3" />
      <ellipse cx="600" cy="78" rx="11" ry="18" fill="none" stroke="#ffda87" stroke-width="5" />
      <use v-for="x in [554, 646]" :key="x" :href="link('star')" :x="x" y="83" />
      <rect
        x="550"
        y="121"
        width="100"
        height="24"
        rx="8"
        fill="#d99345"
        stroke="#602a44"
        stroke-width="3"
      />
      <rect
        x="558"
        y="127"
        width="84"
        height="10"
        rx="5"
        :fill="selected.length ? '#fff8b7' : '#301b35'"
      />
      <path d="M0 233H1200V302H0Z" :fill="paint('deck')" />
      <path d="M0 277H1200M0 283H1200" stroke="#6e3544" stroke-width="3" />
      <g v-for="(id, n) in selected" :key="id">
        <path
          :d="'M' + (420 + id * 120) + ' 189q-20-33 21-50T' + (581 + n * 18) + ' 132'"
          fill="none"
          :stroke="scents[id]"
          stroke-width="6"
          class="cloudinn-steam"
          :style="{ animationDelay: n * 0.28 + 's' }"
        />
        <use :href="link('star')" :x="425 + id * 120" y="147" />
      </g>
      <g v-for="i in 4" :key="i" :transform="'translate(' + (300 + i * 120) + ' 0)'">
        <ellipse cy="255" rx="46" ry="8" fill="#774043" />
        <InnToken
          :stage="2"
          :item="i - 1"
          x="-57"
          y="162"
          width="114"
          height="102"
          :active="selected.includes(i - 1)"
        />
      </g>
      <g v-if="passed" class="cloudinn-pop">
        <circle cx="600" cy="132" r="83" :fill="paint('sun')" />
        <use :href="link('bird')" transform="translate(619 127) scale(1.13)" />
        <use :href="link('ticket')" transform="translate(697 135) rotate(15) scale(.75)" />
        <path d="M674 146Q655 127 680 126Q692 109 704 134Q727 150 703 146Z" fill="#ab6952" />
      </g>
    </g>

    <!-- Ticket booth. The ledger previews only the player's own stamp. -->
    <g v-else-if="index === 3">
      <path d="M0 185H1200V300H0Z" :fill="paint('deck')" />
      <path
        d="M0 232H1200M0 282H1200M291 188 235 300M911 190 965 300"
        stroke="#743941"
        stroke-width="4"
      />
      <g
        v-for="i in 2"
        :key="i"
        :transform="i === 1 ? 'translate(304 0)' : 'translate(896 0) scale(-1 1)'"
      >
        <g class="cloudinn-curtain" :class="{ 'cloudinn-swept': passed }">
          <path d="M-300 0H193Q147 57 28 103L66 210H-320Z" fill="#7c3352" />
          <path
            d="M-16-12H177Q129 72-2 98Q34 149 35 224L-44 242Q-101 214-167 239Q-163 166-111 102L-186 0Z"
            :fill="paint('rose')"
          />
          <path
            d="M82-8Q76 47-35 88Q-59 64-56-13M-72 114Q-40 202-60 233M-109 116Q-146 161-152 231"
            fill="none"
            stroke="#a73249"
            stroke-width="15"
          />
          <path
            d="M168 6Q127 72-6 97Q30 157 24 215"
            fill="none"
            stroke="#ffcc79"
            stroke-width="5"
          />
          <path
            d="M-112 99Q-39 112 3 87V109Q-42 128-116 113Z"
            fill="#ffb452"
            stroke="#712c45"
            stroke-width="2"
          />
          <path d="m-28 114 4 18-18 5 27 30 8-41Z" fill="#ffd685" />
        </g>
      </g>
      <g stroke="#65364b" stroke-width="3.3" transform="rotate(-5 571 150)">
        <path
          d="M423 77Q509 47 570 81Q623 44 715 75V257Q651 234 570 263Q499 234 423 257Z"
          fill="#16505b"
        />
        <path
          d="M432 65Q510 39 570 69Q632 39 705 65V244Q634 219 570 253Q505 222 432 244Z"
          fill="#f8bd72"
        />
        <path d="M435 57Q505 31 570 61V238Q503 208 435 233Z" fill="#ffeaba" />
        <path d="M570 61Q641 30 701 57V233Q639 208 570 238Z" fill="#fff4cd" />
        <path d="M570 67V240" stroke="#c17b59" stroke-width="5" />
        <path
          d="M455 81Q506 62 554 84M455 101Q503 82 553 104M455 120Q509 103 555 125M455 157Q502 142 554 162M455 183Q498 164 554 189M455 202Q501 183 554 208M582 123Q639 103 688 120M583 198Q630 177 688 196"
          fill="none"
          stroke="#b67155"
          stroke-width="2.5"
          opacity=".74"
        />
        <path d="M583 223V56Q593 48 601 48V224l-9-6Z" fill="#db5950" stroke-width="2" />
        <g transform="translate(644 92)">
          <circle r="26" fill="#ffca87" />
          <use :href="link('ella')" transform="translate(0 23) scale(.45)" />
        </g>
        <ellipse
          cx="644"
          cy="156"
          rx="35"
          ry="27"
          fill="none"
          stroke="#d39e76"
          stroke-dasharray="3 6"
        />
        <g v-if="selected.length" :key="'stamp-' + selected[0]" class="cloudinn-pop">
          <InnToken
            :stage="3"
            :item="selected[0]"
            :stamped="passed"
            x="603"
            y="113"
            width="82"
            height="69"
          />
        </g>
        <g transform="translate(475 162) rotate(14) scale(1.2)">
          <path
            d="M-47-26H47V-7a7 7 0 0 0 0 14V26H-47V7a7 7 0 0 0 0-14Z"
            :fill="passed ? '#dbe5ed' : '#ffefcf'"
          />
          <path d="M-2-14H35M-2-4H32M-2 6H20M-2 13H29" stroke="#7c4c44" />
          <InnToken
            v-if="passed && selected.length"
            :stage="3"
            :item="selected[0]"
            stamped
            x="-51"
            y="-29"
            width="55"
            height="45"
          />
          <path
            v-if="!passed"
            d="M-37 11Q-58-13-33-11Q-32-24-15-13Q-5-8-9-2Q13-1 10 9Q-2 19-21 11Q-23 25-37 11Z"
            fill="#ed9844"
            stroke="none"
          />
          <circle v-if="!passed" cx="22" cy="-13" r="5" fill="#e66943" stroke="none" />
        </g>
      </g>
      <g stroke="#573344" stroke-width="3">
        <path
          d="M728 197Q772 130 745 75Q762 90 772 79Q776 48 828 27Q868 121 728 197Z"
          fill="#f1b85a"
        />
        <path
          d="M721 214Q741 160 785 107L828 27Q843 80 807 110L788 111 797 122 747 180Z"
          fill="#ffde85"
        />
        <path d="M710 207 813 56M757 150 766 102M781 115 815 90" fill="none" />
        <path d="M714 209 725 191 729 197Z" fill="#ffe6af" />
        <path d="M739 218V207H779V218L795 233V261H724V233Z" :fill="paint('door')" />
        <path d="M734 208h50v8h-50Z" fill="#eda54a" />
        <circle cx="759" cy="242" r="11" fill="#c24f45" stroke="#ffce74" />
        <use :href="link('star')" x="759" y="242" />
      </g>
      <g :class="{ 'cloudinn-bob': passed }">
        <use :href="link('bird')" transform="translate(413 88) rotate(-15) scale(.9)" />
      </g>
      <g v-if="passed" class="cloudinn-breeze">
        <path
          d="M260 125Q350 172 422 138T543 144M820 120Q845 90 878 120Q914 149 961 105M710 145Q780 122 834 146T922 142"
          stroke="#fff8df"
          fill="none"
          stroke-width="5"
        />
        <use
          v-for="(x, i) in [394, 543, 718, 841]"
          :key="x"
          :href="link('star')"
          :x="x"
          :y="90 + (i % 2) * 58"
        />
      </g>
    </g>

    <!-- The roof. Pull a signal, send the scouts out and free the balloon. -->
    <g v-else>
      <path d="M0 290 160 200H320L477 296M761 302 914 198H1106L1226 289V306H0Z" fill="#963644" />
      <path
        d="M0 273 156 202H296L477 296M761 302 914 198H1106L1226 289"
        stroke="#ef8451"
        stroke-width="8"
        fill="none"
      />
      <path
        d="M280 251H921L1008 303H196Z"
        :fill="paint('deck')"
        stroke="#693743"
        stroke-width="4"
      />
      <path d="M261 268H949M230 286H983" stroke="#753b3e" stroke-width="3" />
      <path
        d="M303 260 237 300M413 260 359 300M505 253 471 300M600 253V300M695 253 729 300M787 260 841 300M897 260 963 300"
        stroke="#a65741"
        stroke-width="3"
      />
      <g
        v-for="(id, i) in [0, 3]"
        :key="id"
        :transform="i === 0 ? 'translate(408 0)' : 'translate(792 0) scale(-1 1)'"
      >
        <path d="M-412 77Q-206 162 0 66" stroke="#6b3646" fill="none" stroke-width="3" />
        <path
          v-for="(y, j) in [92, 106, 115, 119, 119, 114, 104]"
          :key="j"
          d="M-15 0H15L0 32Z"
          :transform="'translate(' + (-351 + j * 43) + ' ' + y + ') rotate(' + (17 - j * 6) + ')'"
          :fill="['#e7624b', '#fff1be', '#41a398'][j % 3]"
        />
        <path d="M-6 260V41H6V260Z" fill="#8f4643" stroke="#5a3045" stroke-width="3" />
        <circle cy="38" r="10" fill="#ffbf59" stroke="#69303a" stroke-width="3" />
        <path
          d="M-22 260V247L-10 231H10L22 247V260Z"
          fill="#d98944"
          stroke="#6f4142"
          stroke-width="3"
        />
        <g class="cloudinn-ribbon" :class="{ 'cloudinn-pulled': selected.includes(id) }">
          <path
            d="M-1 55Q-44 43-94 77L-72 81-79 108Q-45 86-1 88Z"
            :fill="i === 0 ? '#ffb434' : '#2176b2'"
            stroke="#67364a"
            stroke-width="3"
          />
          <path d="M-12 65Q-40 61-69 76" stroke="#fff1ad" fill="none" stroke-width="3" />
          <path d="M-12 57Q33 59 29 98V158" stroke="#87503c" stroke-width="4" fill="none" />
          <circle cx="29" cy="166" r="11" fill="none" stroke="#ffcb5f" stroke-width="6" />
          <use v-if="selected.includes(id)" :href="link('star')" x="29" y="166" />
        </g>
      </g>
      <g v-if="!ending">
        <ellipse cx="600" cy="258" :rx="passed ? 38 : 83" ry="8" fill="#6f3341" opacity=".6" />
        <path
          v-if="!selected.includes(1) && !passed"
          d="M571 225 497 262M629 225 703 262"
          stroke="#78423f"
          stroke-width="4"
        />
        <g
          class="cloudinn-fly"
          :class="{ 'cloudinn-up': passed, 'cloudinn-loose': selected.includes(1) && !passed }"
        >
          <g class="cloudinn-bob">
            <use :href="link('balloon')" transform="translate(600 25) scale(1.2)" />
          </g>
        </g>
        <g
          v-for="i in 2"
          :key="i"
          :transform="i === 1 ? 'translate(495 235)' : 'translate(705 235) scale(-1 1)'"
        >
          <g class="cloudinn-scout" :class="{ 'cloudinn-away': birdFlight }">
            <g class="cloudinn-bob"><use :href="link('bird')" transform="scale(.84)" /></g>
          </g>
        </g>
      </g>
      <g v-else class="cloudinn-pop">
        <use :href="link('balloon')" transform="translate(442 25) scale(.49)" />
        <g transform="translate(600 147) rotate(-6)" stroke="#753749" stroke-width="3">
          <rect
            x="-139"
            y="-85"
            width="292"
            height="184"
            rx="8"
            fill="#572e44"
            opacity=".2"
            stroke="none"
          />
          <rect x="-146" y="-92" width="292" height="184" rx="7" fill="#fff1c7" />
          <rect
            x="-133"
            y="-79"
            width="266"
            height="158"
            fill="none"
            stroke="#ba6347"
            stroke-width="3"
            stroke-dasharray="11 9"
          />
          <rect x="-119" y="-66" width="152" height="131" :fill="paint('sky')" stroke="none" />
          <circle cx="-77" cy="-23" r="23" stroke="none" fill="#ffefd1" />
          <path
            d="M-119 44L-93 12-75 20-58-2-30 24-12 7 33 38V65H-119Z"
            fill="#49737d"
            stroke="none"
          />
          <use :href="link('balloon')" transform="translate(-21 -59) scale(.4)" />
          <use :href="link('bank')" transform="translate(-118 30) scale(.46)" />
          <path d="M47-61V60M63 8H116M63 23H116M63 38H109" stroke="#a66149" stroke-width="2" />
          <rect
            x="76"
            y="-63"
            width="40"
            height="50"
            fill="#ed9064"
            stroke-width="4"
            stroke="#ffc78f"
            stroke-dasharray="4 4"
          />
          <use :href="link('bird')" transform="translate(96 -39) scale(.41)" />
          <path d="M63 63Q88 33 80 58T100 52Q95 60 116 56" fill="none" stroke="#2c7874" />
        </g>
        <g class="cloudinn-bob">
          <use :href="link('bird')" transform="translate(432 183) rotate(-22)" />
          <use :href="link('bird')" transform="translate(772 101) scale(-1 1)" />
        </g>
      </g>
    </g>
    <g v-if="index === 0 || index === 4">
      <use :href="link('bank')" transform="translate(-92 224) scale(1.5)" />
      <use :href="link('bank')" transform="translate(219 266) scale(1.1)" />
      <use :href="link('bank')" transform="translate(792 204) scale(1.7)" />
    </g>
    <g v-if="passed || ending" class="cloudinn-glints">
      <g
        v-for="i in 17"
        :key="i"
        :transform="'translate(' + (350 + ((i * 139) % 493)) + ' ' + (25 + ((i * 43) % 235)) + ')'"
      >
        <use
          :href="link('star')"
          class="cloudinn-twinkle"
          :style="{ animationDelay: -((i % 6) * 0.25) + 's' }"
        />
      </g>
    </g>
  </svg>
</template>

<style scoped>
.cloudinn-sky {
  display: block;
  width: 100%;
  height: 100%;
  overflow: hidden;
  pointer-events: none;
  background: #52395a;
}
.cloudinn-twinkle {
  animation: cloudinn-shimmer 3s ease-in-out infinite;
}
.cloudinn-drift {
  animation: cloudinn-drift 23s ease-in-out infinite alternate;
}
.cloudinn-bob {
  animation: cloudinn-float 4.2s ease-in-out infinite alternate;
}
.cloudinn-wing {
  animation: cloudinn-wing 3.6s ease-in-out infinite alternate;
}
.cloudinn-pop {
  transform-box: fill-box;
  transform-origin: center;
  animation: cloudinn-pop 0.42s ease-out;
}
.cloudinn-hide {
  transform-origin: 664px 230px;
  transition:
    transform 0.68s ease,
    opacity 0.52s ease 0.22s;
}
.cloudinn-hidden {
  transform: translate(77px, -70px) scale(0.3);
  opacity: 0;
}
.cloudinn-lift,
.cloudinn-ribbon,
.cloudinn-scout,
.cloudinn-fly,
.cloudinn-curtain {
  transition: transform 0.8s cubic-bezier(0.22, 0.58, 0.3, 1);
}
.cloudinn-swept {
  transform: translateX(-38px);
}
.cloudinn-raised {
  transform: translateY(-62px);
}
.cloudinn-steam {
  stroke-dasharray: 21 11 1 8;
  animation: cloudinn-curl 2s linear infinite;
}
.cloudinn-breeze {
  stroke-dasharray: 30 7 2 9;
  animation: cloudinn-curl 1.9s linear infinite;
}
.cloudinn-pulled {
  transform: translateY(42px);
}
.cloudinn-scout.cloudinn-away {
  transform: translate(-20px, -127px) rotate(-12deg);
}
.cloudinn-fly {
  transform-origin: 600px 150px;
}
.cloudinn-loose {
  transform: translateY(-18px) rotate(-3deg);
}
.cloudinn-up {
  transform: translateY(-45px) scale(0.66);
}
@keyframes cloudinn-shimmer {
  0%,
  100% {
    opacity: 0.38;
  }
  50% {
    opacity: 1;
  }
}
@keyframes cloudinn-drift {
  from {
    transform: translateX(-18px);
  }
  to {
    transform: translateX(32px);
  }
}
@keyframes cloudinn-float {
  from {
    transform: translateY(-4px);
  }
  to {
    transform: translateY(3px);
  }
}
@keyframes cloudinn-wing {
  from {
    transform: skewX(-8deg);
  }
  to {
    transform: skewX(11deg);
  }
}
@keyframes cloudinn-pop {
  from {
    transform: scale(0.56);
    opacity: 0.3;
  }
  70% {
    transform: scale(1.13);
  }
  to {
    transform: scale(1);
    opacity: 1;
  }
}
@keyframes cloudinn-curl {
  to {
    stroke-dashoffset: -82;
  }
}
@media (prefers-reduced-motion: reduce) {
  .cloudinn-sky * {
    animation: none;
    transition: none;
  }
}
</style>
