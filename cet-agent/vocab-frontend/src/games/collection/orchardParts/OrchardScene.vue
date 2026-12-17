<script setup lang="ts">
import { computed, useId } from 'vue'
import OrchardLoad from './OrchardLoad.vue'
import OrchardGoods from './OrchardGoods.vue'
import OrchardFruit from './OrchardFruit.vue'
import OrchardCat from './OrchardCat.vue'
const props = defineProps<{
  book: 'cet4' | 'cet6'
  index: number
  labels: string[]
  size: number
  ready: boolean
  ending: boolean
}>()
const uid = 'orch-' + useId()
const night = computed(() => props.index === 4 && props.ready)
const sky = computed(() =>
  night.value
    ? ['#181945', '#7f497d', '#ffc272']
    : [
        ['#70ccd4', '#ffedba', '#fff7cd'],
        ['#6dbedb', '#a0e5dc', '#ffebaa'],
        ['#6abed5', '#ffce93', '#fff7ab'],
        ['#ad92c3', '#ff9373', '#ffdc84'],
        ['#483d88', '#be6486', '#ffa076']
      ][props.index]
)
const scenery = [
  '晨光照进果摊，戴草帽的小猫正在备茶馆的果篮',
  '黄色校车在果园停车，老师和孩子们等着苹果',
  '河畔阳伞下，小船靠岸来取野餐包',
  '面包师在店门口等装满水果的绿色货车',
  '日落舞台上，乐队等着最后一篮水果'
]
const delivered = [
  '茶馆的果篮系好丝带，校车快到了',
  '苹果送上校车，老师递出河岸地图',
  '野餐包随船而去，面包师送来留言',
  '面包房的货车出发了，地上露出一张订单',
  '灯串亮起，乐手敲响果箱，为你演奏巡游的第一首歌'
]
</script>

<template>
  <svg
    class="orch-scene"
    viewBox="0 0 960 245"
    preserveAspectRatio="xMidYMid slice"
    role="img"
    :aria-label="ready ? delivered[index] : scenery[index]"
    stroke-linejoin="round"
    stroke-linecap="round"
    :class="{ 'orch-celebrate': night, 'orch-ready': ready }"
  >
    <defs>
      <linearGradient :id="uid + '-sky'" x2="0" y2="100%">
        <stop :stop-color="sky[0]" />
        <stop offset=".48" :stop-color="sky[1]" />
        <stop offset=".83" :stop-color="sky[2]" />
      </linearGradient>
      <linearGradient :id="uid + '-grass'" x2="0" y2="100%">
        <stop :stop-color="index === 4 ? '#684160' : '#c1ce61'" />
        <stop offset="1" :stop-color="index === 4 ? '#243343' : '#588e53'" />
      </linearGradient>
      <radialGradient :id="uid + '-glow'">
        <stop stop-color="#fff6a2" stop-opacity=".82" />
        <stop offset="1" stop-color="#ffbc2b" stop-opacity="0" />
      </radialGradient>
      <g :id="uid + '-tree'">
        <path
          fill="#66383b"
          d="M-14 4Q-5-33-10-75L-47-110l4-8 33 20 3-67H8v58l35-23 5 7L8-85Q1-29 19 2Z"
        />
        <path fill="#995141" d="M-9 0Q-2-37-7-84L-40-110-2-89 1-50-5-1Z" />
        <path
          fill="#154b43"
          d="M-43-77C-84-69-99-98-75-111Q-102-156-57-159C-52-207 2-215 16-181Q70-193 61-151C112-130 87-91 64-95Q72-54 17-70-13-45-43-77"
        />
        <path
          fill="#267350"
          d="M-61-92Q-106-105-70-127q-7-37 26-32 8-38 45-19 41-14 51 25 44 9 23 38-9 21-35 8-24 43-60 9-25 26-40 6"
        />
        <path
          fill="#64a149"
          d="M-61-133q-4-37 28-24 19-41 48-12 21-4 31 19-18-3-27 12-15-12-28 3-29-10-36 12Z"
        />
        <g
          v-for="(p, i) in [
            [-66, -103],
            [-19, -83],
            [35, -97],
            [60, -132],
            [-25, -147],
            [0, -123]
          ]"
          :key="i"
          :transform="`translate(${p[0]} ${p[1]})`"
        >
          <circle r="10" fill="#a53b31" />
          <circle cy="-2" r="9" :fill="i % 2 ? '#ffab3d' : '#ef5241'" />
          <circle cx="-4" cy="-6" r="2.5" fill="#ffe294" />
          <path fill="#a0ce5a" d="M0-10Q4-22 16-17 13-8 0-10" />
        </g>
        <path
          d="M-49-112l7-4m36 10 5 3m56-5 5-6M-14-162l7-5m49 35 6 1M-62-139h5M23-85l3 4"
          fill="none"
          stroke="#b7d668"
          stroke-width="4.5"
        />
      </g>
      <g :id="uid + '-cloud'" fill="#fff7db">
        <path d="M0 13Q2 2 18 7q4-14 19-9 13-31 41-4 22-9 28 11 18-2 23 8Z" />
        <path d="M19 21h40m10 0h12" stroke="#fff7db" stroke-width="4" />
      </g>
      <g :id="uid + '-note'">
        <path d="M0 5v-21l17-4V1" stroke="#ffe27c" stroke-width="4" fill="none" />
        <ellipse cx="-4" cy="5" rx="6" ry="4" fill="#ffe27c" />
        <ellipse cx="13" cy="1" rx="6" ry="4" fill="#ffe27c" />
      </g>
    </defs>
    <!-- The horizon and the action share a safe area in the centre of the panoramic illustration. -->
    <rect width="960" height="245" :fill="`url(#${uid}-sky)`" />
    <g
      :transform="`translate(${[619, 347, 600, 326, 620][index]} ${night ? 56 : 50 + index * 12})`"
    >
      <circle r="73" :fill="`url(#${uid}-glow)`" />
      <circle r="38" fill="#fff3be" opacity=".33" />
      <circle r="29" :fill="night ? '#fff9d6' : '#fff1ab'" />
      <path v-if="night" d="M-13-14h3m-10 9h1M14 11h2" stroke="#f7dd9a" stroke-width="7" />
    </g>
    <g v-if="index === 4" fill="#fff3c3">
      <circle
        v-for="i in 64"
        :key="i"
        :cx="(i * 157) % 960"
        :cy="(i * 51) % 109"
        :r="i % 3 === 0 ? 1.6 : 0.8"
      />
    </g>
    <g v-else class="orch-clouds" opacity=".68">
      <use :href="'#' + uid + '-cloud'" transform="translate(224 37) scale(.8)" />
      <use :href="'#' + uid + '-cloud'" transform="translate(633 78) scale(1.3 .76)" />
      <use :href="'#' + uid + '-cloud'" transform="translate(443 49) scale(.7 .55)" />
      <path
        d="M371 38q6-3 11 5 2-10 10-9M395 53q5-3 9 3 2-7 8-6"
        fill="none"
        stroke="#604257"
        stroke-width="2.6"
      />
    </g>
    <path
      d="M0 80 160 120Q255 29 363 111 495 35 614 128 716 37 787 88L960 102V170H0Z"
      :fill="index === 4 ? '#644271' : '#759c87'"
    />
    <path
      d="M0 144Q131 56 278 138 407 69 551 141 717 76 859 125L960 84V177H0Z"
      :fill="index === 4 ? '#4b365c' : '#94bc63'"
    />
    <g
      v-for="(x, i) in [195, 276, 333, 630, 716, 754]"
      :key="x"
      :transform="`translate(${x} ${i % 2 ? 128 : 134}) scale(${i % 2 ? 0.68 : 0.46})`"
    >
      <rect x="-26" y="-23" width="52" height="33" :fill="index === 4 ? '#8a5265' : '#ffe09f'" />
      <path d="M-35-23 0-50 35-23Z" fill="#ae5144" />
      <path
        d="M-16-13v6m30-6v6M0-2v11"
        :stroke="index === 4 ? '#ffca5f' : '#643a40'"
        stroke-width="8"
      />
      <path fill="#34715b" d="M-56 3q-4-56 7-56t9 56Z" />
    </g>
    <path d="M0 145Q190 104 395 150T960 125V245H0Z" :fill="`url(#${uid}-grass)`" />
    <g v-if="index === 2">
      <path d="M0 144Q476 124 960 141V245H0Z" fill="#29878e" />
      <path d="M0 144Q420 130 960 141L960 166Q600 147 508 195L0 206Z" fill="#62c5ba" />
      <g class="orch-water">
        <path
          v-for="i in 26"
          :key="i"
          :d="`M${(i * 161) % 870} ${141 + ((i * 13) % 74)}h${(i % 3) * 18 + 8}`"
          stroke="#d6ffe1"
          stroke-width="2"
          opacity=".77"
        />
      </g>
      <path d="M0 179Q374 169 454 185T606 245H0Z" fill="#7eac51" />
    </g>
    <path
      v-else
      d="M0 204Q270 189 500 188T960 197V245H0Z"
      :fill="index === 4 ? '#60415d' : '#efbd77'"
    />
    <g :opacity="index === 4 ? 0.55 : 1">
      <use
        v-for="(p, i) in [
          [63, 219, 1.54],
          [173, 175, 0.9],
          [265, 182, 0.72],
          [718, 189, 0.94],
          [812, 184, 0.85],
          [920, 219, 1.43]
        ]"
        :key="i"
        :href="'#' + uid + '-tree'"
        :transform="`translate(${p[0]} ${p[1]}) scale(${p[2]})`"
      />
    </g>
    <path v-if="index === 4" fill="#241539" opacity=".45" d="M0 0h960v245H0Z" />
    <ellipse cx="480" cy="220" rx="182" ry="14" fill="#4d3144" opacity=".19" />
    <!-- Morning market. -->
    <g v-if="index === 0">
      <path d="M332 180V64H619V180" fill="#973e30" stroke="#613339" stroke-width="5" />
      <rect x="343" y="78" width="265" height="96" fill="#67363c" />
      <path stroke="#a56145" stroke-width="6" d="M344 122h264M344 90h264" />
      <g v-for="i in 9" :key="i" :transform="`translate(${345 + (i - 1) * 30} 94)`">
        <rect
          x="3"
          y="4"
          width="22"
          height="21"
          rx="4"
          :fill="['#e7983e', '#c64842', '#7b9d53'][i % 3]"
        />
        <rect x="4" y="1" width="20" height="5" fill="#ffe4a0" />
        <path stroke="#fff0bf" stroke-width="4" d="M10 16h8" />
      </g>
      <path fill="#55282a" opacity=".45" d="M332 69h286v35L332 79Z" />
      <g v-for="i in 11" :key="i">
        <path
          :d="`M${350 + (i - 1) * 23} 27h23L${311 + i * 30} 64q0 32-30 15v-15Z`"
          :fill="i % 2 ? '#b33936' : '#f1b66b'"
        />
        <path
          :d="`M${350 + (i - 1) * 23} 25h23L${311 + i * 30} 63h-30Z`"
          :fill="i % 2 ? '#f36147' : '#fff2be'"
        />
        <path
          :d="`M${311 + (i - 1) * 30} 63h30v10q-15 22-30 0Z`"
          :fill="i % 2 ? '#d84439' : '#ffdda0'"
        />
      </g>
      <path stroke="#73382e" stroke-width="5" d="M350 24h253" />
      <g transform="translate(475 36)">
        <ellipse rx="48" ry="26" fill="#265549" stroke="#ffda82" stroke-width="4" />
        <OrchardFruit label="苹果" x="-20" y="-20" width="40" height="40" />
        <path stroke="#ffc16a" stroke-width="2.5" d="m-33-3 8 3m-8 6 8-2M33-3l-8 3m8 6-8-2" />
      </g>
      <OrchardCat x="422" y="77" width="97" height="106" hat="straw" :happy="ready" />
      <path d="M306 170H643V223H306Z" fill="#9e4d2e" stroke="#653333" stroke-width="3" />
      <path
        v-for="i in 11"
        :key="i"
        :d="`M${293 + i * 30} 175v43`"
        stroke="#cd7440"
        stroke-width="27"
        stroke-linecap="square"
      />
      <path stroke="#763321" stroke-width="12" d="M297 169H650" />
      <path stroke="#fbc574" stroke-width="9" d="M297 164H650" />
      <OrchardGoods :index="0" x="300" y="102" width="91" height="68" label="苹果" />
      <OrchardGoods :index="0" x="370" y="122" width="67" height="50" label="李子" />
      <OrchardGoods :index="0" x="556" y="106" width="85" height="62" label="梨" />
      <OrchardGoods :index="0" x="523" y="124" width="62" height="49" label="桃子" />
      <g transform="translate(478 191)">
        <rect
          x="-78"
          y="-21"
          width="156"
          height="50"
          rx="7"
          fill="#277367"
          stroke="#ffdb82"
          stroke-width="4"
        />
        <OrchardLoad
          :index="index"
          :labels="labels"
          :size="size"
          :ready="ready"
          x="-102"
          y="-41"
          width="204"
          height="75"
        />
      </g>
      <g v-if="ready" class="orch-arrive" transform="translate(309 144)">
        <path
          fill="#fff2c5"
          stroke="#855332"
          stroke-width="3"
          d="M3 57h88l-8 8H12ZM8 16h67v11q0 30-33 30T8 27Zm67 9q31-4 17 12l-22 8Z"
        />
        <path stroke="#6c9b5e" stroke-width="7" d="M15 28h53" />
        <path
          stroke="#fff9dc"
          fill="none"
          stroke-width="4"
          d="M29 9q-6-6 1-11t0-12M50 8q-6-7 0-12"
        />
      </g>
    </g>
    <!-- School bus and the riverside map. -->
    <g v-else-if="index === 1">
      <g :class="{ 'orch-depart': ready }">
        <path
          d="M314 192V96q0-30 25-30h234q34 0 39 37l8 30 28 7q14 4 14 20v32Z"
          fill="#ffbc38"
          stroke="#683b2f"
          stroke-width="4"
        />
        <path d="M335 64h238q30 0 36 31H318q3-28 17-31" fill="#ffd566" />
        <rect
          x="378"
          y="54"
          width="138"
          height="29"
          rx="9"
          fill="#452d34"
          stroke="#ffcc4d"
          stroke-width="3"
        />
        <text
          x="447"
          y="74"
          text-anchor="middle"
          font-size="16"
          font-weight="800"
          letter-spacing="1.8"
          fill="#ffe28e"
        >
          SCHOOL BUS
        </text>
        <path stroke="#a53030" stroke-width="10" d="M340 81h17m183 0h17" />
        <path d="M321 145h291v37H321Z" fill="#ee892c" />
        <g
          v-for="(coat, i) in ['gray', 'ginger', 'cream', 'ginger'] as const"
          :key="i"
          :transform="`translate(${328 + i * 56} 95)`"
        >
          <rect width="48" height="47" rx="4" fill="#346269" stroke="#4f3d38" stroke-width="3" />
          <path d="M4 42V4h36Z" fill="#56969a" />
          <OrchardCat x="3" y="1" width="42" height="47" :coat="coat" :happy="ready" />
        </g>
        <path d="M554 95h43l14 47h-57Z" stroke="#4c3435" stroke-width="3" fill="#41777a" />
        <OrchardCat coat="gray" x="555" y="96" width="41" height="46" hat="cap" :happy="ready" />
        <path stroke="#453234" stroke-width="5" d="M320 146h292M320 159h288" />
        <path d="M313 188h352" stroke="#30323c" stroke-width="11" />
        <g v-for="x in [365, 607]" :key="x" :transform="`translate(${x} 190)`">
          <circle r="27" fill="#252d3c" />
          <circle r="17" fill="#f3b65a" />
          <circle r="13" fill="#f7df99" />
          <circle r="7" fill="#7e4433" />
        </g>
        <rect x="634" y="152" width="21" height="16" rx="5" fill="#fff5a8" />
        <path d="M320 166h11" stroke="#cc3946" stroke-width="8" />
        <OrchardLoad
          :index="index"
          :labels="labels"
          :size="size"
          :ready="ready"
          x="376"
          y="141"
          width="201"
          height="78"
        />
      </g>
      <g v-if="ready" transform="translate(582 138) rotate(-9)">
        <g class="orch-arrive">
          <path
            d="M0 6 25 0l24 7 25-7v65l-25 7-24-9-25 7Z"
            fill="#fff2b9"
            stroke="#663733"
            stroke-width="2"
          />
          <path d="M1 52q30 0 37-24t36-8" stroke="#60b1b6" stroke-width="9" fill="none" />
          <path
            d="M11 18q2 13 17 14t25 15"
            stroke="#a85037"
            stroke-width="2.7"
            stroke-dasharray="4 4"
            fill="none"
          />
          <path d="m50 40 12 13m-11 0 10-13" stroke="#cb332f" stroke-width="4" />
        </g>
      </g>
    </g>
    <!-- Party on the river bank. -->
    <g v-else-if="index === 2">
      <path d="M340 160h93l33 46H279Z" fill="#b72e37" />
      <path
        d="M292 201h164m-146-14h136m-114-16h104M354 160l-44 45m81-45-10 45m35-45 18 45"
        stroke="#ffd69c"
        stroke-width="7"
      />
      <g transform="translate(380 76) rotate(-10)">
        <path d="M0-39V112" stroke="#653336" stroke-width="7" />
        <path d="M-102 0Q-62-46 0-39 69-43 102 0Z" fill="#ed5c3b" />
        <path d="M-62 0Q-47-33 0-39-14-29-20 0ZM62 0Q47-33 0-39 14-29 20 0Z" fill="#fff3d1" />
        <path
          v-for="i in 5"
          :key="i"
          :d="`M${-102 + (i - 1) * 40.8} 0q20 31 40.8 0Z`"
          :fill="i % 2 ? '#bc3833' : '#ffdc91'"
        />
        <circle cy="-40" r="6" fill="#ffdf93" />
      </g>
      <OrchardCat
        coat="cream"
        x="335"
        y="88"
        width="72"
        height="82"
        scarf="#c85141"
        :happy="ready"
      />
      <g transform="translate(296 135)">
        <path
          fill="#edbc65"
          stroke="#91422f"
          stroke-width="2"
          d="M4 34h42l-7 6H10ZM9 12h28v7q0 14-14 14T9 19Zm28 3q14-3 9 7l-10 5Z"
        />
        <path stroke="#fff6d2" stroke-width="4" d="M12 21h22" />
      </g>
      <g :class="{ 'orch-sail': ready }">
        <g class="orch-drift">
          <path d="M563 43v142" stroke="#553539" stroke-width="5" />
          <path d="M558 56 444 145H558Z" fill="#fff8d7" />
          <path d="M558 56 516 89h42Zm0 53h-68l-22 19h90Z" fill="#e05646" />
          <path d="M569 54 627 142h-58Z" fill="#ffd477" />
          <path d="M564 42 604 51 564 61Z" fill="#ce3544" />
          <OrchardCat coat="gray" hat="cap" x="551" y="105" width="65" height="72" :happy="ready" />
          <path
            d="M429 161q112 13 226 0l-36 47H470Z"
            fill="#b14a32"
            stroke="#633333"
            stroke-width="4"
          />
          <path d="M435 170q103 13 211 0" fill="none" stroke="#ffd77d" stroke-width="8" />
          <circle
            v-for="i in 3"
            :key="i"
            :cx="553 + i * 18"
            cy="191"
            r="6"
            stroke="#ffe3a5"
            stroke-width="3.5"
            fill="#316361"
          />
          <OrchardLoad
            :index="index"
            :size="size"
            :labels="labels"
            :ready="ready"
            x="413"
            y="136"
            width="164"
            height="63"
          />
        </g>
        <path
          d="M463 208q8 6 16 0t16 0 16 0 16 0 16 0 16 0 16 0 16 0 16 0 16 0 16 0"
          fill="none"
          stroke="#c5ecdf"
          stroke-width="4"
        />
      </g>
      <g v-if="ready" transform="translate(325 157)">
        <g class="orch-arrive">
          <rect width="84" height="53" rx="9" fill="#f9bd5c" stroke="#753d32" stroke-width="3" />
          <circle cx="22" cy="27" r="16" fill="#704533" />
          <path d="M18 21v12m7-12v12M47 14h27M56 23h9" stroke="#ffe4a6" stroke-width="4" />
          <path d="M46 38v-5m6 8V31m6 13V28m6 12v-8m6 6v-4" stroke="#ae4938" stroke-width="3" />
        </g>
      </g>
    </g>
    <!-- The baker opens the shutters. -->
    <g v-else-if="index === 3">
      <path
        d="M365 188V64L427 18h164l60 47v123Z"
        fill="#ffdd98"
        stroke="#64323c"
        stroke-width="4"
      />
      <path
        d="M399 136V94a31 31 0 0 1 62 0v42Zm154 0V94a31 31 0 0 1 62 0v42Z"
        fill="#ffab55"
        stroke="#965538"
        stroke-width="6"
      />
      <path d="M430 66v64m153-64v64M400 97h59m96 0h58" stroke="#8e4d37" stroke-width="5" />
      <path fill="#a52f38" stroke="#662e39" stroke-width="4" d="M349 65 420 16h170l76 49Z" />
      <path fill="#cf5345" d="m361 60 56-38h172l62 38Z" />
      <path d="M402 43h201m-211 9h222M420 32h172" stroke="#a13b35" stroke-width="3" />
      <rect
        x="446"
        y="24"
        width="120"
        height="41"
        rx="20"
        fill="#72333c"
        stroke="#ffda8d"
        stroke-width="3"
      />
      <path fill="#f7ad49" d="M470 48c0-21 68-21 68 0q-1 9-33 9t-35-9" />
      <path stroke="#ffe190" stroke-width="4.2" d="M488 36l5 9m8-11 5 9m9-8 5 9" />
      <path fill="#983e39" d="M355 62h89v49h-89Z" />
      <OrchardCat coat="cream" hat="chef" x="368" y="43" width="65" height="72" :happy="ready" />
      <g :class="{ 'orch-depart': ready }">
        <OrchardLoad
          x="291"
          y="101"
          width="348"
          height="128"
          :index="index"
          :labels="labels"
          :size="size"
          :ready="ready"
        />
      </g>
      <OrchardGoods
        v-if="ready"
        x="606"
        y="155"
        width="87"
        height="69"
        :index="index"
        label="橙子"
      />
      <g v-if="ready" transform="translate(568 152) rotate(7)">
        <g class="orch-arrive">
          <path fill="#ffecb9" stroke="#72383b" stroke-width="3" d="M0 0h62v63H0Z" />
          <path d="M0 0 31 30 62 0" stroke="#c38754" stroke-width="3" fill="none" />
          <circle cx="31" cy="30" r="16" fill="#b33540" />
          <text x="31" y="37" text-anchor="middle" font-size="21" font-weight="800" fill="#fff5cb">
            ?
          </text>
        </g>
      </g>
    </g>
    <!-- Lantern concert. The band only plays when the last order has been delivered. -->
    <g v-else>
      <path d="M323 206V47h314v159" stroke="#a55d3f" stroke-width="13" fill="none" />
      <path
        d="M316 48q164-41 328 0v24q-164-31-328 0Z"
        fill="#9e3849"
        stroke="#e69550"
        stroke-width="3"
      />
      <path
        d="M325 50q155-39 310 0"
        stroke="#f4c470"
        stroke-width="3.5"
        stroke-dasharray="1 13"
        fill="none"
      />
      <use :href="'#' + uid + '-note'" transform="translate(467 54) scale(1.45)" />
      <path
        v-if="ready"
        d="M348 50 299 200h191L366 50ZM604 50 465 205h183L621 50Z"
        fill="#ffdf78"
        opacity=".18"
      />
      <path d="M306 169h348v49H306Z" fill="#894338" stroke="#3d293d" stroke-width="4" />
      <path d="M312 180h336m-336 15h336m-336 14h336" stroke="#c27343" stroke-width="8" />
      <g class="orch-musicians">
        <OrchardCat
          coat="cream"
          x="352"
          y="76"
          width="82"
          height="91"
          scarf="#386c87"
          :happy="ready"
        />
        <OrchardCat x="438" y="68" width="91" height="100" hat="straw" :happy="ready" />
        <OrchardCat
          coat="gray"
          x="530"
          y="79"
          width="80"
          height="88"
          scarf="#ca5143"
          :happy="ready"
        />
        <path
          d="M374 160q-36-18-10-36 8-5 15 7 9-6 14 1l30-20 6 9-32 20c4 11-4 17-11 15Z"
          fill="#ffb548"
          stroke="#703334"
          stroke-width="3"
        />
        <circle cx="379" cy="140" r="7" fill="#653736" />
        <path stroke="#fff2a2" stroke-width="2" d="M367 148l57-32" />
        <path stroke="#25243b" stroke-width="4" d="M488 166v-27" />
        <rect
          x="480"
          y="115"
          width="17"
          height="28"
          rx="8.5"
          fill="#293448"
          stroke="#e9a567"
          stroke-width="3"
        />
        <path stroke="#e9a567" stroke-width="2" d="M482 125h13m-13 6h13" />
        <path
          class="orch-drum"
          stroke="#ffe2b1"
          stroke-width="4"
          d="M550 157 531 125m52 32 25-33"
        />
        <path d="M530 147h72v35h-72Z" fill="#ad5236" stroke="#6a3541" stroke-width="3" />
        <path
          stroke="#f7ac54"
          stroke-width="5"
          fill="none"
          d="M530 154h72m-72 10h72m-72 11h72M535 147v35m61-35v35"
        />
        <path v-if="ready && book === 'cet4'" fill="#388158" d="M555 173q1-18 23-15-3 19-23 15Z" />
        <path
          v-else-if="ready"
          fill="#ffed86"
          stroke="#884629"
          stroke-width="1.7"
          d="m566 149 4 9 11 1-8 7 2 11-9-5-10 5 3-11-8-7 11-1Z"
        />
      </g>
      <g v-if="ready" fill="#fde592">
        <use
          v-for="(p, i) in [
            [320, 115],
            [441, 86],
            [590, 76],
            [637, 143]
          ]"
          :key="i"
          :href="'#' + uid + '-note'"
          :transform="`translate(${p[0]} ${p[1]}) rotate(${i % 2 ? 12 : -13}) scale(.83)`"
        />
        <OrchardLoad
          :index="0"
          :labels="labels"
          :size="size"
          :ready="ready"
          x="386"
          y="149"
          width="187"
          height="74"
        />
      </g>
      <OrchardLoad
        v-else
        :index="index"
        :labels="labels"
        :size="size"
        :ready="ready"
        x="385"
        y="149"
        width="190"
        height="74"
      />
      <g class="orch-audience">
        <g
          v-for="(x, i) in [203, 258, 311, 360, 405, 550, 606, 654, 703, 760]"
          :key="x"
          :transform="`translate(${x} ${224 + (i % 3) * 10})`"
        >
          <path d="M-31 38v-53l15 8q17-6 33 0l14-8v53Z" :fill="i % 2 ? '#2c2747' : '#1d2039'" />
          <path d="M-24 5h-6v-15l13 7" fill="none" stroke="#995671" stroke-width="2" />
          <path
            v-if="ready"
            d="M23 6l14-32"
            :stroke="i % 2 ? '#fac469' : '#69d3be'"
            stroke-width="5"
          />
        </g>
      </g>
    </g>
    <!-- Two strings of orchard bunting leave the central action clear on narrow screens. -->
    <g
      v-for="side in [0, 1]"
      :key="side"
      :transform="side ? 'translate(960 0) scale(-1 1)' : undefined"
    >
      <path d="M0 0Q171 111 352 5" fill="none" stroke="#4f363c" stroke-width="3" />
      <g
        v-for="i in 9"
        :key="i"
        :transform="`translate(${i * 37} ${222 * ((i * 37) / 352) - 217 * ((i * 37) / 352) ** 2}) rotate(${28 - i * 6})`"
      >
        <path
          v-if="index < 3"
          :fill="['#e34839', '#ffe67c', '#2b8c86'][i % 3]"
          d="M-13 0H13L0 22Z"
        />
        <g v-else>
          <circle v-if="night" r="32" cy="13" :fill="`url(#${uid}-glow)`" />
          <path stroke="#463142" stroke-width="4" d="M0 0v9" />
          <ellipse cy="14" rx="7" ry="10" :fill="night ? '#fff3ae' : '#ffb869'" />
        </g>
      </g>
      <path fill="#19493f" d="M0 245v-69q45-25 89 20 54-7 73 30 66-20 100 19Z" />
      <path fill="#4b8750" d="M0 235q69-69 156 10H0Z" />
      <g
        v-for="i in 14"
        :key="i"
        :transform="`translate(${i * 16} ${191 + i * 3.4 + (i % 3) * 7})`"
      >
        <path fill="#8fb64e" d="M0 7Q7-4 14 0 8 9 0 7" />
        <path d="M-4 0h8M0 4v-8" :stroke="i % 2 ? '#ff9165' : '#ffdb79'" stroke-width="5" />
        <circle r="2" fill="#fff4b6" />
      </g>
    </g>
    <g v-if="ready">
      <g
        v-for="i in ending ? 41 : 12"
        :key="i"
        :transform="`translate(${276 + ((i * 127) % 407)} ${13 + ((i * 67) % 180)}) rotate(${(i * 39) % 180})`"
      >
        <path
          class="orch-confetti"
          :style="{ animationDelay: -i * 0.28 + 's' }"
          :fill="['#ffed90', '#ed6053', '#fffcda', '#6fead3'][i % 4]"
          d="M0-8 2-2 6 0 2 2 0 8-2 2-6 0-2-2Z"
        />
      </g>
    </g>
  </svg>
</template>

<style scoped>
.orch-scene {
  display: block;
  width: 100%;
  height: 100%;
  overflow: hidden;
}
@keyframes orch-clouds {
  to {
    transform: translateX(23px);
  }
}
@keyframes orch-drift {
  to {
    transform: translateY(3px) rotate(0.5deg);
  }
}
@keyframes orch-dance {
  to {
    transform: translateY(-4px);
  }
}
@keyframes orch-play {
  to {
    transform: rotate(-14deg);
  }
}
@keyframes orch-arrive {
  from {
    opacity: 0;
    transform: translateY(18px) scale(0.75);
  }
}
@keyframes orch-confetti {
  0%,
  100% {
    opacity: 0.2;
    transform: scale(0.33);
  }
  45% {
    opacity: 0.94;
    transform: scale(1);
  }
}
.orch-depart {
  transform: translateX(-52px);
}
.orch-sail {
  transform: translateX(43px);
}
@media (prefers-reduced-motion: no-preference) {
  .orch-clouds,
  .orch-water {
    animation: orch-clouds 17s ease-in-out infinite alternate;
  }
  .orch-water {
    animation-duration: 4s;
  }
  .orch-drift {
    transform-origin: 522px 200px;
    animation: orch-drift 1.85s ease-in-out infinite alternate;
  }
  .orch-celebrate .orch-musicians,
  .orch-celebrate .orch-audience {
    animation: orch-dance 0.42s ease-in-out infinite alternate;
  }
  .orch-celebrate .orch-audience {
    animation-direction: alternate-reverse;
  }
  .orch-celebrate .orch-drum {
    transform-origin: 570px 142px;
    animation: orch-play 0.21s ease-in-out infinite alternate;
  }
  .orch-arrive {
    animation: orch-arrive 0.42s ease-out;
    transform-box: fill-box;
    transform-origin: center;
  }
  .orch-confetti {
    animation: orch-confetti 2.32s ease-in-out infinite;
  }
  .orch-depart,
  .orch-sail {
    transition: transform 0.9s ease;
  }
}
</style>
