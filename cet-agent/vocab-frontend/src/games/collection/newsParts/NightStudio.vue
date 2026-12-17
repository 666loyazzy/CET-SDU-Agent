<script setup lang="ts">
import { computed, useId } from 'vue'
import type { StageProps } from '../stageKit'

const props = defineProps<Pick<StageProps, 'index' | 'passed' | 'ending' | 'selected' | 'data'>>()
const key = 'news-' + useId()
const paint = (name: string) => 'url(#' + key + '-' + name + ')'
const onAir = computed(() => props.ending || (props.index === 7 && props.passed))
const caption = computed(() =>
  props.ending
    ? '零点快讯播出后，灯火通明的阅览车驶过夜色中的梧桐市'
    : [
        '夹在台灯下的现场底片和照相机',
        '正在转动的采访录音带',
        '剪辑台的三格现场片段',
        '亮着灯的流动阅览车',
        '正在出稿的电传打印机',
        '调度台的模拟时钟',
        '梧桐市的沿河街区',
        '话筒、混音台与直播灯'
      ][props.index]
)
const buildings = Array.from({ length: 32 }, (_, i) => ({
  x: i * 31 - 12,
  y: 78 + ((i * 47 + 17) % 79),
  width: 26 + ((i * 13) % 20)
}))
const needles = computed(() =>
  props.index === 5 && props.selected.length
    ? Number(props.data.options[props.selected[0]].slice(-2))
    : null
)
const film = computed(() => [
  ...props.selected,
  ...[0, 1, 2].filter((id) => !props.selected.includes(id))
])
</script>

<template>
  <svg
    class="nn-scene"
    viewBox="0 0 960 250"
    preserveAspectRatio="xMidYMid slice"
    role="img"
    :aria-label="caption"
    :class="{ 'nn-live': onAir, 'nn-good': passed || ending }"
  >
    <defs>
      <linearGradient :id="key + '-sky'" x2="0" y2="1">
        <stop stop-color="#151636" />
        <stop offset=".52" stop-color="#50356e" />
        <stop offset=".84" stop-color="#bf557c" />
        <stop offset="1" stop-color="#ffab80" />
      </linearGradient>
      <linearGradient :id="key + '-desk'" x2=".1" y2="1">
        <stop stop-color="#a85666" />
        <stop offset=".45" stop-color="#6b3855" />
        <stop offset="1" stop-color="#37203f" />
      </linearGradient>
      <linearGradient :id="key + '-metal'" x2=".2" y2="1">
        <stop stop-color="#f8c690" />
        <stop offset=".18" stop-color="#d68a76" />
        <stop offset=".24" stop-color="#ae6269" />
        <stop offset=".91" stop-color="#643859" />
        <stop offset="1" stop-color="#331d40" />
      </linearGradient>
      <linearGradient :id="key + '-paper'" x2=".17" y2="1">
        <stop stop-color="#fff1c1" />
        <stop offset="1" stop-color="#dea17d" />
      </linearGradient>
      <linearGradient :id="key + '-light'" x2="0" y2="1">
        <stop stop-color="#ffcb79" stop-opacity=".5" />
        <stop offset="1" stop-color="#ffa360" stop-opacity=".02" />
      </linearGradient>
      <radialGradient :id="key + '-halo'">
        <stop stop-color="#ffc978" stop-opacity=".72" />
        <stop offset="1" stop-color="#fd7685" stop-opacity="0" />
      </radialGradient>
      <pattern :id="key + '-windows'" width="23" height="19" patternUnits="userSpaceOnUse">
        <path d="M2 3h3v4H2zm12 0h4v4h-4zM8 13h3v4H8z" fill="#ffba90" opacity=".69" />
        <path d="M8 3h3v4H8zM2 13h3v4H2z" fill="#be84c8" opacity=".5" />
      </pattern>
      <pattern :id="key + '-mesh'" width="5" height="5" patternUnits="userSpaceOnUse">
        <circle cx="2" cy="2" r="1.35" fill="#39243d" />
      </pattern>
      <g :id="key + '-library'">
        <path
          d="M-73 49v-69H73v69M-85-20L0-58l85 38Z"
          fill="#473259"
          stroke="#1c1938"
          stroke-width="4"
        />
        <path d="M-59-25L0-49l59 24Z" fill="#231f46" />
        <path d="M-84-17H84M-82 49H82M-89 55H89" stroke="#ae6b84" stroke-width="5" />
        <path
          d="M-55 40V5a10 10 0 0 1 20 0v35zm90 0V5a10 10 0 0 1 20 0v35zM-13 45V8a13 13 0 0 1 26 0v37"
          fill="#161830"
          stroke="#291e3b"
          stroke-width="4"
        />
        <path
          v-for="n in 4"
          :key="n"
          :transform="'translate(' + [-67, -24, 24, 67][n - 1] + ' 0)'"
          d="M-6-12H6L4-8v48l2 4H-6l2-4V-8Z"
          fill="#926080"
        />
        <circle cy="-34" r="7" fill="#e39991" />
        <path d="M0-39v5l4 2" stroke="#653b5a" fill="none" stroke-width="2" />
      </g>
      <g :id="key + '-bus'" stroke="#271b3c" stroke-width="4">
        <rect x="-130" y="-37" width="257" height="82" rx="14" fill="#e68549" />
        <path d="M-129 5v-29q0-13 14-13h216l11 5 13 37v14h-254" fill="#ffc35e" />
        <path d="M-132 23h261M-126-31h233" stroke="#fff09b" stroke-width="4" />
        <rect x="-135" y="33" width="270" height="9" rx="3" fill="#8c4c55" />
        <rect x="-86" y="-45" width="104" height="8" rx="3" fill="#f8b05a" />
        <path d="M91-23h17l10 28H91Z" fill="#4d416a" />
        <g v-for="n in 5" :key="n" :transform="'translate(' + (-117 + (n - 1) * 34) + ' -22)'">
          <rect width="28" height="27" rx="3" fill="#fff4b5" stroke-width="3" />
          <path
            v-if="n % 2 === 0 || ending"
            d="M6 26q1-10 7-10t9 10"
            :fill="n % 2 === 0 ? '#844362' : '#433862'"
            stroke="none"
          />
          <circle v-if="n % 2 === 0 || ending" cx="13" cy="13" r="5" fill="#402542" stroke="none" />
          <path
            v-if="n % 2 === 0 || ending"
            d="M14 20l4 1 5-3v6l-5 2-4-1Z"
            fill="#eba969"
            stroke-width="1"
          />
          <path v-else d="M5 24v-9m6 9V9m7 15 4-14" stroke="#c26b58" stroke-width="4" />
        </g>
        <path d="M56 35v-58h28v58Z" fill="#533753" />
        <path d="M62-18h6V5h-6zm11 0h6V5h-6z" fill="#ffde84" stroke="none" />
        <g v-for="x in [-84, 88]" :key="x" :transform="'translate(' + x + ' 42)'">
          <circle r="16" fill="#211d38" />
          <circle r="8" fill="#d08f72" />
          <circle r="3" fill="#fed790" stroke="none" />
        </g>
        <rect x="116" y="22" width="11" height="7" rx="2" fill="#fffbd3" stroke="none" />
        <circle cx="127" cy="25" r="29" :fill="paint('halo')" stroke="none" />
      </g>
    </defs>

    <!-- The newsroom overlooks the river. The window becomes the whole city on location. -->
    <path d="M0 0h960v250H0z" :fill="paint('sky')" />
    <circle cx="674" cy="48" r="69" :fill="paint('halo')" opacity=".4" />
    <path d="M683 25a23 23 0 1 0 14 33 22 22 0 0 1-14-33" fill="#ffe4ab" />
    <circle
      v-for="n in 53"
      :key="n"
      :cx="(n * 137) % 955"
      :cy="10 + ((n * 71) % 86)"
      :r="n % 4 ? 0.7 : 1.4"
      fill="#ffdbbb"
      :opacity="n % 3 ? 0.42 : 0.9"
    />
    <path
      d="M0 119l100-17 35 5 77-22 57 10 50-11 41 4 85-15 47 9 118-12 105 36 42-5 80-22 123 32v67H0Z"
      fill="#644373"
    />
    <g v-for="(b, i) in buildings" :key="b.x">
      <rect
        :x="b.x"
        :y="b.y"
        :width="b.width"
        height="125"
        :fill="['#292245', '#423061', '#30254e'][i % 3]"
      />
      <rect :x="b.x + 2" :y="b.y + 2" :width="b.width - 5" height="110" :fill="paint('windows')" />
      <path :d="'M' + b.x + ' ' + b.y + 'h' + b.width" stroke="#bd6a91" />
    </g>
    <g transform="translate(756 36)" fill="none" stroke="#261f45" stroke-width="4">
      <path d="M0 0l-17 134M0 0l16 134M-6 63 13 108h-26L7 63M-16 45h32M-12 49h24" />
      <circle class="nn-blink" r="3" fill="#ff8783" stroke="none" />
    </g>
    <path d="M0 161h960v57H0z" fill="#4a345e" />
    <path
      v-for="n in 70"
      :key="n"
      :d="'M' + ((n * 81) % 960) + ' ' + (164 + ((n * 17) % 41)) + 'h' + (8 + (n % 5) * 6)"
      :stroke="['#744977', '#fda67c', '#bc6288'][n % 3]"
      stroke-width="2"
      opacity=".65"
    />
    <g v-if="index === 6 || ending">
      <path
        d="M45 153Q251 162 360 92q132 101 280 0 109 70 275 52M0 150h960"
        stroke="#362244"
        stroke-width="5"
        fill="none"
      />
      <path d="M352 179V85h16v94m263 0V85h16v94M0 148h960" stroke="#1e1a39" stroke-width="8" />
      <path d="M52 146h865" stroke="#ffc279" stroke-dasharray="3 12" stroke-width="4" />
      <g transform="translate(533 38)" stroke="#2f2241" stroke-width="4">
        <path d="M-24 108V28L0-14l24 42v80Z" fill="#a55071" />
        <path d="M-30 31 0-17l30 48Z" fill="#482e57" />
        <circle cy="57" r="17" fill="#ffcf7e" />
        <path d="M-4 46 0 57l9 3M-11 81h22m-22 10h22" fill="none" />
      </g>
      <path d="M0 205h960v45H0Z" fill="#231d3b" />
      <path d="M0 226h960" stroke="#d47a76" stroke-width="3" stroke-dasharray="31 22" />
      <g
        class="nn-driving"
        :style="{
          transform:
            'translate(' +
            (ending ? 490 : passed ? 557 : 391 + selected.length * 33) +
            'px, 172px) scale(' +
            (ending ? 1 : 0.73) +
            ')'
        }"
      >
        <use :href="'#' + key + '-bus'" />
      </g>
      <g v-for="x in [82, 282, 697, 875]" :key="x" :transform="'translate(' + x + ' 70)'">
        <path d="M0 145V15Q0 0 15 0h17" fill="none" stroke="#211a32" stroke-width="7" />
        <path d="M19 7q8-18 28 0Z" fill="#39223c" />
        <path d="M22 8h22" stroke="#fff1a9" stroke-width="4" />
        <path d="M22 10h22l45 133H-19Z" :fill="paint('light')" />
        <circle cx="33" cy="9" r="31" :fill="paint('halo')" />
      </g>
      <g v-if="ending" transform="translate(404 64)">
        <path
          v-for="n in 3"
          :key="n"
          :class="'nn-signal nn-wave-' + n"
          :d="
            'M' +
            -10 * n +
            ' ' +
            (20 - 10 * n) +
            'a' +
            14 * n +
            ' ' +
            14 * n +
            ' 0 0 1 ' +
            20 * n +
            ' 0'
          "
          fill="none"
          stroke="#ffe6a5"
          stroke-linecap="round"
          stroke-width="4"
        />
        <circle cy="20" r="5" fill="#fff2aa" />
      </g>
    </g>
    <g v-else>
      <path
        d="M36 0h24v201H36zm195 0h12v201h-12zm506 0h10v201h-10zm149 0h26v201h-26zM0 164h960v13H0z"
        fill="#211b39"
      />
      <path
        d="M60 0h28L60 71zm183 0h58l-58 143zm504 0h92l-72 168h-20z"
        fill="#f4afd3"
        opacity=".058"
      />
      <path d="M0 176h960v74H0Z" :fill="paint('desk')" />
      <path
        d="M0 179h960M0 192h205m551 0h204M0 235h960"
        stroke="#ffa979"
        stroke-width="3"
        opacity=".37"
      />
      <ellipse cx="476" cy="209" rx="236" ry="24" fill="#311d3c" opacity=".76" />
      <!-- Articulated lamp, stack of review copies and coffee. -->
      <path d="M65 211v-12q6-14 44-14t45 14v12Z" fill="#332141" stroke="#1b1730" stroke-width="5" />
      <path d="M135 193 92 75l137-47" stroke="#201a38" stroke-width="21" fill="none" />
      <path d="M135 193 92 75l137-47" stroke="#885070" stroke-width="6" fill="none" />
      <circle cx="92" cy="75" r="15" :fill="paint('metal')" stroke="#211831" stroke-width="5" />
      <g transform="translate(243 42) rotate(-27)">
        <path d="M-41 17H39l57 180H-93Z" :fill="paint('light')" />
        <circle cy="17" r="13" fill="#fff7c7" />
        <path
          d="M-44 19q5-22 23-30v-13h42v13q18 7 23 30Z"
          :fill="paint('metal')"
          stroke="#291a3b"
          stroke-width="4"
        />
        <path d="M-41 19h82" stroke="#ffcd86" stroke-width="6" />
      </g>
      <g transform="translate(816 126)" stroke="#201733" stroke-width="4">
        <path d="M-25 59H99v22H-25zm7-21h110v20H-18z" fill="#d99a81" />
        <path d="M45 36h52v23H45zm8 23h53v23H53z" fill="#87466b" />
        <path d="M59 42h27M70 66h23" stroke="#edb582" />
        <path d="M28 34V-5h46v39Z" fill="#bf656b" />
        <path d="M37-6l-9-38m21 38 4-59m9 59 8-43" stroke="#ffaa77" stroke-width="6" />
      </g>
      <g transform="translate(729 156)">
        <path d="M18 12h13q17 14-10 28" stroke="#f3b182" stroke-width="7" fill="none" />
        <path d="M-26 5h52l-6 47h-40Z" fill="#e58669" stroke="#3b2341" stroke-width="4" />
        <ellipse rx="26" ry="7" cy="5" fill="#40243e" stroke="#ffc887" stroke-width="4" />
        <path
          class="nn-steam"
          d="M-7-8q10-10 0-20t0-19M4-10q7-6 0-14t0-17"
          stroke="#ffe0ad"
          opacity=".65"
          stroke-width="3"
          fill="none"
        />
      </g>

      <g v-if="index === 0" transform="translate(516 118) rotate(5)">
        <rect
          x="-127"
          y="-92"
          width="254"
          height="192"
          rx="3"
          :fill="paint('paper')"
          stroke="#38203d"
          stroke-width="4"
        />
        <rect x="-114" y="-81" width="228" height="149" :fill="paint('sky')" />
        <circle cx="81" cy="-52" r="14" fill="#ffc887" />
        <path d="M-113 39h226v29h-226Z" fill="#131732" />
        <use :href="'#' + key + '-library'" transform="translate(-7 -11)" />
        <path d="M-113 49h226" stroke="#915e85" stroke-width="4" stroke-dasharray="12 5" />
        <use v-if="passed" :href="'#' + key + '-bus'" transform="translate(27 26) scale(.53)" />
        <path d="M-40-102h84v28h-84Z" transform="rotate(-8)" fill="#f8c47c" opacity=".81" />
        <path d="M-35 84h94m6 0h28" stroke="#aa685a" stroke-width="4" />
      </g>
      <g
        v-if="index === 0"
        transform="translate(351 161) rotate(-6)"
        stroke="#17142e"
        stroke-width="5"
      >
        <path d="M-62 42v-75h22v-12h44l13 12h50v75Z" :fill="paint('metal')" />
        <path d="M-60-12H65v44H-60Z" fill="#3e2c50" />
        <circle r="39" fill="#825374" />
        <circle r="30" fill="#292343" />
        <circle r="21" fill="#403868" />
        <circle cx="-7" cy="-8" r="8" fill="#86c0d6" stroke="none" />
        <path d="M33-21h20" stroke="#ffd48d" />
        <circle v-if="passed" cx="41" cy="-23" r="56" :fill="paint('halo')" stroke="none" />
      </g>

      <g v-else-if="index === 1" transform="translate(480 119)">
        <rect
          x="-165"
          y="-88"
          width="330"
          height="180"
          rx="14"
          :fill="paint('metal')"
          stroke="#261c36"
          stroke-width="6"
        />
        <rect x="-150" y="-73" width="300" height="125" rx="8" fill="#30213e" />
        <path d="M-115 19-36 45H35L118 18" stroke="#ca825f" stroke-width="6" fill="none" />
        <g v-for="x in [-76, 76]" :key="x" :transform="'translate(' + x + ' -12)'">
          <g class="nn-spin">
            <circle r="56" fill="#17162f" stroke="#ce8073" stroke-width="4" />
            <circle r="42" fill="#844159" stroke="#4f2943" stroke-width="14" />
            <path
              v-for="n in 3"
              :key="n"
              :transform="'rotate(' + n * 120 + ')'"
              d="M-6 0-17-49Q0-55 17-49L6 0Z"
              fill="#edac7b"
            />
            <circle r="14" fill="#33213e" stroke="#ffd696" stroke-width="5" />
          </g>
        </g>
        <rect x="-126" y="59" width="210" height="23" rx="2" fill="#271d39" />
        <path
          v-for="n in 40"
          :key="n"
          :d="'M' + (n * 5 - 124) + ' 70v-' + (2 + ((n * 13) % 9)) + 'v' + (4 + 2 * ((n * 13) % 9))"
          :stroke="n < selected.length * 20 + 1 ? '#84ffe5' : '#ffbe7b'"
          stroke-width="3"
        />
        <circle cx="121" cy="70" r="9" class="nn-indicator" />
      </g>

      <g v-else-if="index === 2" transform="translate(480 117) rotate(-3)">
        <rect
          x="-210"
          y="-76"
          width="420"
          height="152"
          rx="6"
          fill="#241830"
          stroke="#cc7575"
          stroke-width="3"
        />
        <path
          d="M-202-64h404M-202 64h404"
          stroke="#e49b79"
          stroke-width="9"
          stroke-dasharray="12 7"
        />
        <g v-for="(id, i) in film" :key="id" :transform="'translate(' + (i - 1) * 134 + ' 0)'">
          <rect
            x="-63"
            y="-51"
            width="126"
            height="102"
            :fill="paint('sky')"
            :stroke="selected.includes(id) ? '#ffcf86' : '#835076'"
            stroke-width="3"
          />
          <use v-if="id === 0" :href="'#' + key + '-bus'" transform="scale(.43)" />
          <use v-else-if="id === 1" :href="'#' + key + '-library'" transform="scale(.63)" />
          <g v-else fill="#ffbb63" stroke="#582e4c" stroke-width="4">
            <circle cy="-23" r="9" />
            <circle cy="24" r="9" />
            <path d="M-31 20q12-12 12-24a19 19 0 0 1 38 0q0 12 12 24Z" />
            <path d="M-37 8q-10-17 3-24M37 8q10-17-3-24" stroke="#ffe293" fill="none" />
          </g>
        </g>
      </g>

      <g v-else-if="index === 3" transform="translate(480 134) scale(1.32)">
        <ellipse rx="196" ry="18" cy="54" :fill="paint('halo')" />
        <use :href="'#' + key + '-bus'" />
        <g v-if="selected.length" transform="translate(68 -51)">
          <path d="M-34-34h68v30H6L0 4l-7-8h-27Z" fill="#fff4cc" />
          <text text-anchor="middle" y="-12" font-size="17" font-weight="800" fill="#452445">
            {{ data.options[selected[0]] }}
          </text>
        </g>
      </g>

      <g v-else-if="index === 4" transform="translate(480 157)">
        <rect
          x="-145"
          y="-60"
          width="290"
          height="110"
          rx="10"
          :fill="paint('metal')"
          stroke="#251830"
          stroke-width="6"
        />
        <path d="M-128-44H128" stroke="#311e3e" stroke-width="16" />
        <g :transform="'translate(0 ' + (passed ? -24 : -selected.length * 9) + ')'">
          <path d="M-98-108H95l7 90H-103Z" :fill="paint('paper')" />
          <path d="M-82-87H80" stroke="#5b2b43" stroke-width="12" />
          <path
            d="M-80-70H80m-160 10h105m-105 10H50m-130 10H80"
            stroke="#995260"
            stroke-width="4"
          />
          <path
            v-for="n in selected.length"
            :key="n"
            :d="'M-82 ' + (-70 + 10 * (n - 1)) + 'h112'"
            stroke="#ffbd48"
            stroke-width="6"
            opacity=".8"
          />
        </g>
        <path d="M-143-30h286l23 73H-166Z" fill="#753951" stroke="#301e3b" stroke-width="5" />
        <path
          v-for="n in 3"
          :key="n"
          :d="'M' + (-119 - n * 3) + ' ' + (n * 17 - 34) + 'h' + (234 + n * 6)"
          stroke="#ffca8a"
          stroke-width="11"
          stroke-dasharray="16 5"
        />
        <rect x="-74" y="29" width="148" height="10" rx="4" fill="#e49873" />
        <circle cx="128" cy="-44" r="6" class="nn-indicator" />
      </g>

      <g v-else-if="index === 5" transform="translate(480 121)">
        <circle r="95" fill="#352241" stroke="#241933" stroke-width="7" />
        <circle r="85" :fill="paint('paper')" stroke="#cb786a" stroke-width="7" />
        <path
          v-for="n in 60"
          :key="n"
          :transform="'rotate(' + n * 6 + ')'"
          :d="n % 5 ? 'M0-77v5' : 'M0-77v12'"
          :stroke-width="n % 5 ? 1.5 : 4"
          stroke="#74344a"
        />
        <path
          d="M0-41V7"
          :transform="'rotate(' + (330 + (needles ?? 20) * 0.5) + ')'"
          stroke="#311f39"
          stroke-width="8"
          stroke-linecap="round"
        />
        <path
          d="M0-60V9"
          :transform="'rotate(' + (needles ?? 20) * 6 + ')'"
          stroke="#b43e55"
          stroke-width="5"
          stroke-linecap="round"
        />
        <circle r="7" fill="#552139" />
        <path d="M-41 102h82" stroke="#3b1c3a" stroke-width="11" />
      </g>

      <g v-else-if="index === 7" transform="translate(480 134)">
        <g transform="translate(-57 -45) rotate(-10)" stroke="#211630" stroke-width="5">
          <path d="M-48-3v28q0 46 48 46t48-46V-3M0 70v32" stroke-width="10" fill="none" />
          <rect x="-34" y="-65" width="68" height="116" rx="32" :fill="paint('metal')" />
          <rect
            x="-27"
            y="-55"
            width="54"
            height="85"
            rx="25"
            :fill="paint('mesh')"
            stroke="none"
          />
          <path d="M-31-11h62M0-64v105" stroke="#ffd491" stroke-width="7" />
          <circle cy="39" r="5" class="nn-indicator" stroke="none" />
        </g>
        <rect
          x="24"
          y="-85"
          width="130"
          height="46"
          rx="7"
          :fill="onAir ? '#ed4862' : '#38203a'"
          stroke="#281832"
          stroke-width="6"
        />
        <text
          x="89"
          y="-54"
          text-anchor="middle"
          font-size="22"
          font-weight="900"
          :fill="onAir ? '#fff8bd' : '#ec8c83'"
        >
          {{ onAir ? 'ON AIR' : 'STANDBY' }}
        </text>
        <path
          d="M-142 15h294l27 68h-356Z"
          :fill="paint('metal')"
          stroke="#24162e"
          stroke-width="6"
        />
        <g v-for="n in 9" :key="n" :transform="'translate(' + (n * 32 - 160) + ' 27)'">
          <path d="M0 0v44" stroke="#3c1e3c" stroke-width="6" />
          <rect
            x="-10"
            :y="n <= selected.length ? 0 : 13 + ((n * 11) % 21)"
            width="20"
            height="12"
            rx="2"
            :fill="n <= selected.length ? '#6cf4d3' : '#fbc58b'"
            stroke="#271735"
            stroke-width="3"
          />
        </g>
      </g>
      <g v-if="passed" transform="translate(641 183) rotate(-12)">
        <circle r="24" fill="#144449" stroke="#acf0ce" stroke-width="3" />
        <path
          d="M-11 0l8 8L12-8"
          fill="none"
          stroke="#b0ffda"
          stroke-linecap="round"
          stroke-width="5"
        />
      </g>
    </g>
  </svg>
</template>

<style scoped>
.nn-scene {
  display: block;
  width: 100%;
  height: 100%;
  overflow: hidden;
  background: #241b40;
  isolation: isolate;
  font-family: system-ui, sans-serif;
}
.nn-indicator {
  fill: #ff7a63;
}
.nn-good .nn-indicator {
  fill: #84f7be;
}
.nn-live .nn-signal {
  opacity: 0.9;
}
@media (prefers-reduced-motion: no-preference) {
  .nn-scene {
    animation: nn-develop 0.37s ease-out both;
  }
  .nn-spin {
    animation: nn-roll 5s linear infinite;
  }
  .nn-driving {
    transition: transform 0.45s ease-out;
  }
  .nn-good .nn-spin {
    animation-play-state: paused;
  }
  .nn-blink,
  .nn-signal {
    animation: nn-beacon 2.4s ease-in-out infinite;
  }
  .nn-wave-2 {
    animation-delay: 0.4s;
  }
  .nn-wave-3 {
    animation-delay: 0.8s;
  }
  .nn-steam {
    animation: nn-wisp 3s ease-in-out infinite;
  }
}
@keyframes nn-develop {
  from {
    filter: brightness(0.7);
  }
  to {
    filter: brightness(1);
  }
}
@keyframes nn-roll {
  to {
    transform: rotate(1turn);
  }
}
@keyframes nn-beacon {
  50% {
    opacity: 0.18;
  }
}
@keyframes nn-wisp {
  0%,
  100% {
    opacity: 0.06;
    transform: translateY(4px);
  }
  50% {
    opacity: 0.78;
    transform: translateY(-5px);
  }
}
</style>
