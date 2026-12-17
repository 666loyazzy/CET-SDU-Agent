<script setup lang="ts">
defineOptions({ name: 'MuseumRoom' })
import { computed, ref, useId } from 'vue'
import type { StageProps } from '../stageKit'
import Artifact from './Artifact.vue'
import Gallery from './Gallery.vue'
import Theatre from './Theatre.vue'
import { crateY, exhibit, exhibits, rooms, seasonId } from './exhibits'

const props = defineProps<StageProps>()
const uid = 'mm-desk-' + useId()
const paint = (name: string) => 'url(#' + uid + name + ')'
const location = (id: number) => 353 + props.order.indexOf(id) * 98
const chosen = (id: number) => props.selected.includes(id)
const first = computed(() => props.selected[0])
const cartX = computed(() => {
  const last = props.selected[props.selected.length - 1]
  return last === undefined ? 500 : location(last)
})
const boxes = computed(() => [...new Set(props.order.map((id) => seasonId(props, id)))])
const flash = ref<{ x: number; y: number }>()
function light(event: PointerEvent) {
  const canvas = event.currentTarget as SVGSVGElement
  const matrix = canvas.getScreenCTM()
  if (!matrix) return
  const pos = new DOMPoint(event.clientX, event.clientY).matrixTransform(matrix.inverse())
  flash.value = { x: pos.x, y: pos.y }
}
</script>

<template>
  <svg
    class="mm-gallery"
    xmlns="http://www.w3.org/2000/svg"
    viewBox="0 0 1000 240"
    preserveAspectRatio="xMidYMid slice"
    role="img"
    :aria-label="
      ending
        ? '月下归舟，白发观众举起纸兔'
        : rooms[index] + '，' + (passed ? '已完成' : '移动光束查看展品')
    "
    @pointermove="light"
    @pointerdown="light"
    @pointerleave="flash = undefined"
    @pointercancel="flash = undefined"
  >
    <defs>
      <linearGradient :id="uid + 'wood'" x2="0" y2="1">
        <stop stop-color="#b66c41" />
        <stop offset=".17" stop-color="#7d3b34" />
        <stop offset=".72" stop-color="#542434" />
        <stop offset="1" stop-color="#311c2e" />
      </linearGradient>
      <linearGradient :id="uid + 'brass'" x2=".3" y2="1">
        <stop stop-color="#774032" />
        <stop offset=".22" stop-color="#ecaa59" />
        <stop offset=".5" stop-color="#ffe0a1" />
        <stop offset=".68" stop-color="#d17e3c" />
        <stop offset="1" stop-color="#693537" />
      </linearGradient>
      <linearGradient :id="uid + 'pane'" x2=".8" y2=".25">
        <stop stop-color="#e3ffff" stop-opacity=".42" />
        <stop offset=".23" stop-color="#96eaf2" stop-opacity=".17" />
        <stop offset=".95" stop-color="#2e5d74" stop-opacity=".17" />
        <stop offset="1" stop-color="#bad9fc" stop-opacity=".46" />
      </linearGradient>
      <radialGradient :id="uid + 'halo'">
        <stop stop-color="#ffeac0" stop-opacity=".78" />
        <stop offset="1" stop-color="#ffb64c" stop-opacity="0" />
      </radialGradient>
      <radialGradient :id="uid + 'torch'">
        <stop stop-color="#fff9bc" stop-opacity=".32" />
        <stop offset=".72" stop-color="#ffe395" stop-opacity=".16" />
        <stop offset=".8" stop-color="#ffc775" stop-opacity=".25" />
        <stop offset="1" stop-color="#fff8c6" stop-opacity="0" />
      </radialGradient>
      <radialGradient :id="uid + 'vignette'">
        <stop offset=".6" stop-color="#161730" stop-opacity="0" />
        <stop offset="1" stop-color="#080e24" stop-opacity=".5" />
      </radialGradient>
    </defs>
    <Gallery :index="index" />
    <ellipse cx="500" cy="194" rx="228" ry="21" fill="#080c20" opacity=".48" />
    <g v-if="index === 0 || index === 1 || index === 6">
      <path
        d="M273 181L305 163H695L727 181V193H273Z"
        :fill="paint('wood')"
        stroke="#351d27"
        stroke-width="2"
      />
      <path d="M282 193H718V201H282Z" fill="#3b1c2e" />
      <path d="M273 182H727M284 195H716" fill="none" stroke="#db8e51" stroke-width="2" />
      <g v-for="x in [307, 693]" :key="x" :transform="'translate(' + x + ' 0)'">
        <path
          d="M-13 194H13V200L8 205Q17 215 6 218H11V224H-11V218H-6Q-17 215 -8 205L-13 200Z"
          :fill="paint('wood')"
          stroke="#391e2c"
          stroke-width="2"
        />
        <path d="M-8 205H8M-6 217H6" stroke="#df9e5e" stroke-width="2" />
      </g>
      <path
        d="M364 197Q391 207 409 197Q455 218 500 198Q545 218 591 197Q609 207 636 197"
        stroke="#945239"
        stroke-width="4"
        fill="none"
      />
      <path d="M484 195L500 211L516 195Z" fill="#c17b4b" stroke="#edb066" />
    </g>

    <!-- A drying line of prints and the central exhibition frame. -->
    <g v-if="index === 0">
      <path d="M221 32Q500 106 779 32" fill="none" stroke="#fcbb79" stroke-width="2" />
      <g
        v-for="(id, n) in order"
        :key="id"
        :transform="
          'translate(' +
          [332, 405, 595, 668][n] +
          ' ' +
          [54, 63, 63, 54][n] +
          ') rotate(' +
          [9, -8, 6, -9][n] +
          ')'
        "
      >
        <g v-show="!chosen(id)">
          <rect x="-36" y="3" width="76" height="54" fill="#111733" opacity=".6" />
          <Artifact :kind="exhibit(props, id)" x="-40" y="1" width="80" height="54" />
        </g>
        <path d="M-3 -9H3V10H-3Z" fill="#db9958" stroke="#7b4335" stroke-width="1.5" />
        <circle r="2" fill="#ffeba8" />
      </g>
      <path
        d="M440 176L481 61H518L560 176H547L517 116H483L453 176Z"
        fill="#904732"
        stroke="#451b2d"
        stroke-width="3"
      />
      <path d="M494 30H506V152H494Z" :fill="paint('wood')" />
      <rect
        x="417"
        y="46"
        width="166"
        height="115"
        rx="3"
        :fill="paint('brass')"
        stroke="#391e2d"
        stroke-width="4"
      />
      <rect
        x="426"
        y="55"
        width="148"
        height="97"
        fill="#3c2832"
        stroke="#733647"
        stroke-width="3"
      />
      <rect
        x="432"
        y="60"
        width="136"
        height="87"
        fill="#213347"
        stroke="#ffcb79"
        stroke-width="2"
      />
      <g v-if="!selected.length" key="empty-frame" transform="translate(500 103)">
        <circle r="37" :fill="paint('halo')" opacity=".4" />
        <circle r="27" fill="#173049" stroke="#b17b50" stroke-width="2" />
        <path
          v-for="i in 6"
          :key="i"
          d="M-20 -15Q-12 -25 2 -23L14 1L5 -6Z"
          :transform="'rotate(' + i * 60 + ')'"
          stroke="#fac57c"
          stroke-width="1.8"
          fill="#6f5042"
        />
        <path d="M-7 0H7M0 -7V7" stroke="#ffdf98" stroke-width="2" />
      </g>
      <Artifact
        v-else
        :key="'photo-' + first"
        class="mm-develop"
        :kind="exhibit(props, first)"
        x="430"
        y="57"
        width="140"
        height="94"
      />
      <path d="M413 155H587V163H413Z" :fill="paint('wood')" stroke="#edb460" stroke-width="2" />
      <g transform="translate(355 142)">
        <Artifact kind="darkroom" x="-39" y="-20" width="78" height="52" />
      </g>
      <g transform="translate(628 145) rotate(8)">
        <path d="M-38 7L15 -12L41 -3L0 21Z" fill="#ecc187" stroke="#783f33" stroke-width="2" />
        <path d="M-38 7L0 8L15 -12" fill="none" stroke="#ae6a45" stroke-width="1.5" />
        <circle cy="7" r="6" fill="#b53c3e" stroke="#f68256" stroke-width="1.5" />
      </g>
    </g>

    <g v-else-if="index === 1">
      <path d="M340 92L691 31V165L340 104Z" fill="#ffdf87" :opacity="passed ? 0.8 : 0.26" />
      <path d="M340 97L688 54M340 101L690 142" stroke="#fff6bd" opacity=".4" />
      <g transform="translate(334 99)">
        <circle r="71" :fill="paint('halo')" />
        <path
          d="M-24 68H22L6 59V17H-6V58Z"
          :fill="paint('brass')"
          stroke="#592e35"
          stroke-width="2"
        />
        <path
          d="M-12 -24H9L21 -35V35L9 24H-12Q-37 0 -12 -24Z"
          :fill="paint('wood')"
          stroke="#e9b363"
          stroke-width="2"
        />
        <ellipse cx="22" rx="7" ry="32" fill="#fff4ad" stroke="#ffcd62" stroke-width="3" />
        <path d="M-16 -12H1M-17 -4H-1M-17 4H-1M-16 12H1" stroke="#f0ac56" stroke-width="3" />
      </g>
      <path d="M660 52L698 25V175L660 153Z" fill="#ffe7b7" stroke="#8c654d" stroke-width="3" />
      <path d="M657 54L701 24M657 151L701 178" stroke="#ffcb6b" stroke-width="4" />
      <path d="M372 164H642V176H372Z" :fill="paint('wood')" stroke="#e49751" stroke-width="2" />
      <g v-for="n in 3" :key="n" :transform="'translate(' + (500 + (n - 2) * 93) + ' 98)'">
        <rect
          x="-42"
          y="-49"
          width="84"
          height="106"
          rx="5"
          :fill="selected[n - 1] != null ? '#ffeac0' : paint('pane')"
          stroke="#71382d"
          stroke-width="4"
        />
        <rect
          x="-39"
          y="-46"
          width="78"
          height="99"
          rx="3"
          fill="none"
          stroke="#ffc276"
          stroke-width="2"
        />
        <path d="M-14 56V63H-30V70H30V63H14V56Z" :fill="paint('brass')" />
        <!-- Numeric option IDs can collide with Vue's generated keys for empty SVG groups. -->
        <g v-if="selected[n - 1] != null" :key="'panel-' + selected[n - 1]" class="mm-insert">
          <Artifact
            :kind="exhibit(props, selected[n - 1])"
            x="-39"
            y="-28"
            width="78"
            height="54"
            :active="passed"
          />
        </g>
        <g v-else key="empty-panel">
          <path
            d="M0 -20V13M-11 2L0 14L11 2"
            stroke="#ffde91"
            stroke-width="3"
            stroke-linecap="round"
            fill="none"
          />
        </g>
        <path d="M-18 52L-15 37H15L18 52Z" fill="#6e3e33" stroke="#e2aa64" />
        <path
          v-for="i in n"
          :key="'tick' + i"
          :d="'M' + (i - (n + 1) / 2) * 4 + ' 41v7'"
          stroke="#ffda8d"
          stroke-width="2"
        />
      </g>
    </g>
    <g v-else-if="index === 2">
      <rect
        x="291"
        y="57"
        width="418"
        height="142"
        rx="6"
        :fill="paint('wood')"
        stroke="#421f2d"
        stroke-width="4"
      />
      <path
        d="M284 48H716V61H284ZM284 188H716V203H284Z"
        :fill="paint('wood')"
        stroke="#e5a051"
        stroke-width="2"
      />
      <g
        v-for="n in 8"
        :key="n"
        :transform="'translate(' + (302 + ((n - 1) % 4) * 100) + ' ' + (n > 4 ? 128 : 66) + ')'"
      >
        <rect
          width="96"
          height="55"
          rx="3"
          :fill="paint('wood')"
          stroke="#301a28"
          stroke-width="2"
        />
        <path d="M30 31Q48 50 66 31" stroke="#d48957" fill="none" stroke-width="5" />
        <rect
          x="29"
          y="10"
          width="38"
          height="15"
          fill="#e6b984"
          stroke="#593633"
          stroke-width="2"
        />
        <path d="M33 17H63" stroke="#95523d" stroke-width="2" />
      </g>
      <g v-for="(id, n) in order" :key="id" :transform="'translate(' + (349 + 100 * n) + ' 107)'">
        <path d="M-48 7H48L52 35H-52Z" fill="#301c2b" stroke="#e4ac6a" stroke-width="1.5" />
        <g class="mm-file" :transform="chosen(id) ? 'translate(0 -40)' : 'translate(0 2)'">
          <path
            d="M-39 29V-26H-34V-34H-11L-7 -26H39V29Z"
            fill="#e3ad72"
            stroke="#442632"
            stroke-width="3"
          />
          <rect x="-36" y="-23" width="72" height="56" rx="2" fill="#ffedbe" />
          <Artifact
            :kind="exhibit(props, id)"
            x="-33"
            y="-22"
            width="66"
            height="44"
            :advanced="book === 'cet6'"
          />
          <path v-if="chosen(id)" d="M-30 24H28M-20 30H20" stroke="#b07852" stroke-width="2" />
        </g>
        <rect
          x="-47"
          y="16"
          width="94"
          height="45"
          rx="3"
          :fill="paint('wood')"
          stroke="#2b1623"
          stroke-width="3"
        />
        <rect x="-41" y="21" width="82" height="33" fill="none" stroke="#b0754e" />
        <path d="M-17 33Q0 52 17 33" stroke="#452133" stroke-width="7" fill="none" />
        <path
          d="M-17 30Q0 49 17 30"
          :stroke="chosen(id) ? '#ffefa5' : '#db8e4b'"
          stroke-width="5"
          fill="none"
        />
        <circle v-for="x in [-17, 17]" :key="x" :cx="x" cy="30" r="4" fill="#ffdd82" />
      </g>
    </g>

    <g v-else-if="index === 3">
      <g
        v-for="(id, n) in order"
        :key="id"
        :transform="'translate(' + (500 + (n - 1) * 128) + ' 100)'"
      >
        <path d="M-46 58H46L53 98H-53Z" :fill="paint('wood')" stroke="#271929" stroke-width="3" />
        <path d="M-53 98H53M-37 65H38" stroke="#df9c5a" stroke-width="3" />
        <rect x="-20" y="73" width="40" height="13" rx="2" :fill="paint('brass')" />
        <path d="M-14 79H14" stroke="#7c4a35" stroke-width="2" />
        <path d="M-57 47H57V57H-57Z" :fill="paint('brass')" stroke="#663032" stroke-width="2" />
        <ellipse cy="41" rx="48" ry="5" fill="#10162e" opacity=".64" />
        <g class="mm-enclosure" :transform="chosen(id) ? 'translate(0 -26)' : ''">
          <rect
            x="-52"
            y="-42"
            width="104"
            height="87"
            rx="4"
            :fill="paint('pane')"
            stroke="#8ec5c9"
            stroke-width="2"
          />
          <path
            d="M-55 -42H55V-48H-55Z"
            :fill="paint('brass')"
            stroke="#754239"
            stroke-width="1.5"
          />
          <path d="M-5 -52V-83M5 -52V-83" stroke="#bf955a" stroke-width="2" />
          <path d="M-17 -52H17L11 -40H-11Z" fill="#ca884f" stroke="#794137" stroke-width="2" />
          <ellipse cy="-39" rx="11" ry="3" fill="#fff7b0" />
        </g>
        <path d="M-12 -39H12L53 43H-53Z" fill="#fff7ba" :opacity="chosen(id) ? 0.34 : 0.14" />
        <ellipse rx="64" ry="65" :fill="paint('halo')" :opacity="chosen(id) ? 0.88 : 0.32" />
        <g
          v-if="!passed || !chosen(id)"
          class="mm-enclosure"
          :transform="chosen(id) ? 'translate(0 -24) scale(1.18)' : ''"
        >
          <Artifact
            :kind="exhibit(props, id)"
            x="-47"
            y="-27"
            width="94"
            height="63"
            :advanced="book === 'cet6'"
            inspection
          />
        </g>
        <path
          v-if="!chosen(id)"
          d="M-47 -32V19M-44 -36H-29M38 -28L22 -13"
          stroke="#b7eaf8"
          stroke-width="2"
          fill="none"
          opacity=".84"
        />
        <path
          v-else-if="passed"
          d="M-21 -18L21 22M21 -18L-21 22"
          stroke="#f3ad70"
          stroke-width="5"
        />
      </g>
    </g>

    <g v-else-if="index === 4">
      <path d="M299 173H701" stroke="#fadd95" stroke-width="2" stroke-dasharray="4 5" />
      <g v-for="id in order" :key="id" :transform="'translate(' + location(id) + ' 115)'">
        <path
          d="M-42 40V-31C-42 -89 42 -89 42 -31V40Z"
          :fill="chosen(id) ? '#cc8052' : '#4e373d'"
          stroke="#bc8758"
          stroke-width="3"
        />
        <path
          d="M-36 40V-30C-36 -80 36 -80 36 -30V40Z"
          :fill="chosen(id) ? '#fad898' : '#24364e'"
          stroke="#141e37"
          stroke-width="2"
        />
        <path d="M-36 10H36M-36 35H36M0 11V40" stroke="#9e6954" stroke-width="1.6" />
        <Artifact :kind="exhibit(props, id)" x="-36" y="-44" width="72" height="48" />
        <path d="M-47 39H47V46H-47Z" :fill="paint('wood')" stroke="#c38659" stroke-width="2" />
        <circle
          cy="-69"
          r="12"
          :fill="chosen(id) ? '#ffdc84' : '#14253d'"
          stroke="#dfa360"
          stroke-width="2"
        />
        <text
          v-if="chosen(id)"
          y="-64"
          text-anchor="middle"
          font-weight="bold"
          font-size="15"
          fill="#6d3835"
        >
          {{ selected.indexOf(id) + 1 }}
        </text>
        <path v-else d="M-4 -69H4" stroke="#f8ce86" stroke-width="2" />
        <circle
          cy="58"
          r="5"
          :fill="chosen(id) ? '#ffdf6f' : '#273b4f'"
          stroke="#cf965e"
          stroke-width="2"
        />
      </g>
      <g class="mm-cart" :transform="'translate(' + cartX + ' 182)'">
        <ellipse cy="27" rx="54" ry="5.5" fill="#10172b" opacity=".6" />
        <path
          d="M-24 24L-35 -23L-45 -26M-32 10H34L40 7"
          fill="none"
          stroke="#4c2832"
          stroke-width="8"
          stroke-linecap="round"
        />
        <path
          d="M-24 24L-35 -23L-45 -26M-32 10H34L40 7"
          fill="none"
          stroke="#dfa454"
          stroke-width="4"
          stroke-linecap="round"
        />
        <circle
          v-for="x in [-23, 24]"
          :key="x"
          :cx="x"
          cy="20"
          r="7"
          fill="#1b213f"
          stroke="#ffce75"
          stroke-width="2"
        />
        <Artifact kind="packing" x="-33" y="-31" width="68" height="46" />
      </g>
    </g>

    <g v-else-if="index === 5">
      <rect
        x="299"
        y="41"
        width="402"
        height="156"
        rx="3"
        fill="#1b1c30"
        stroke="#935443"
        stroke-width="6"
      />
      <path
        d="M307 39L476 193M475 39L307 193M524 39L693 193M693 39L524 193"
        stroke="#413240"
        stroke-width="8"
      />
      <g v-for="x in [310, 500, 690]" :key="x">
        <rect
          :x="x - 7"
          y="32"
          width="14"
          height="174"
          :fill="paint('wood')"
          stroke="#2c1523"
          stroke-width="2"
        />
        <path :d="'M' + x + ' 40V203'" stroke="#cd804d" stroke-width="2" stroke-dasharray="2 7" />
      </g>
      <g v-for="y in [40, 91, 141, 191]" :key="y">
        <rect
          x="290"
          :y="y"
          width="420"
          height="9"
          :fill="paint('wood')"
          stroke="#391d2c"
          stroke-width="1.5"
        />
        <path :d="'M290 ' + y + 'H710'" stroke="#dd9a60" stroke-width="2" />
      </g>
      <g
        v-for="id in order"
        :key="id"
        :transform="'translate(' + location(id) + ' ' + crateY(data.options[id]) + ')'"
      >
        <circle v-if="chosen(id)" r="47" :fill="paint('halo')" />
        <g class="mm-box" :transform="chosen(id) ? 'scale(1.28)' : ''">
          <Artifact
            :kind="exhibit(props, id)"
            :season="id"
            x="-38"
            y="-28"
            width="76"
            height="51"
            :marked="chosen(id)"
          />
        </g>
        <path
          v-if="chosen(id)"
          d="M-39 -16L-34 -10L-26 -22"
          fill="none"
          stroke="#ffdc75"
          stroke-linecap="round"
          stroke-width="3"
        />
      </g>
    </g>

    <g v-else-if="index === 6">
      <g
        v-for="(season, n) in boxes"
        :key="season"
        :transform="'translate(' + (n ? 621 : 379) + ' 137)'"
      >
        <g
          class="mm-box"
          :transform="
            selected.length && seasonId(props, first) === season ? 'translate(0 -14)' : ''
          "
        >
          <ellipse
            v-if="selected.length && seasonId(props, first) === season"
            rx="94"
            ry="89"
            :fill="paint('halo')"
          />
          <Artifact
            :kind="exhibits[5][season]"
            :season="season"
            x="-80"
            y="-61"
            width="160"
            height="107"
            :marked="!!selected.length && seasonId(props, first) === season"
          />
        </g>
      </g>
      <path d="M441 156L452 72H548L559 156" fill="#38192c" stroke="#8b4b3d" stroke-width="4" />
      <rect
        x="432"
        y="36"
        width="136"
        height="120"
        rx="4"
        :fill="paint('wood')"
        stroke="#462638"
        stroke-width="3"
      />
      <rect
        x="440"
        y="43"
        width="120"
        height="104"
        rx="1"
        fill="#ffe4ae"
        stroke="#813932"
        stroke-width="2"
      />
      <path d="M449 62H551M449 134H551" stroke="#bf8b55" stroke-width="2" />
      <path
        d="M477 53V39H491Q492 24 500 24Q508 24 509 39H523V53Z"
        :fill="paint('brass')"
        stroke="#7d4b3d"
        stroke-width="2"
      />
      <circle cx="500" cy="34" r="4" fill="#55283a" />
      <Artifact
        v-if="passed"
        key="returned"
        :kind="book === 'cet4' ? 'thread' : 'patch'"
        x="446"
        y="61"
        width="108"
        height="72"
        :advanced="book === 'cet6'"
        class="mm-develop"
      />
      <Artifact
        v-else-if="selected.length"
        :key="'manifest-' + first"
        :kind="exhibit(props, first)"
        :season="seasonId(props, first)"
        x="446"
        y="62"
        width="108"
        height="72"
        class="mm-insert"
      />
      <g v-else key="blank-manifest" stroke="#9e7052" stroke-width="2" fill="none">
        <path d="M457 84H543M457 98H543M457 112H543M478 69V127" />
        <path d="M485 76H534M485 91H520M485 105H530M485 120H505" stroke-width="3" />
        <circle cx="467" cy="75" r="3" />
        <circle cx="467" cy="91" r="3" />
        <circle cx="467" cy="105" r="3" />
        <circle cx="467" cy="120" r="3" />
      </g>
      <g transform="translate(549 163) rotate(7)">
        <path
          d="M-20 -3Q-16 -13 -7 -10V-15C-10 -40 10 -40 7 -15V-10Q16 -13 20 -3Z"
          :fill="paint('wood')"
          stroke="#341b28"
          stroke-width="2"
        />
        <rect
          x="-22"
          y="-4"
          width="44"
          height="8"
          fill="#963747"
          stroke="#d68756"
          stroke-width="2"
        />
      </g>
    </g>

    <Theatre v-else :selected="selected" :passed="passed" :ending="ending" />

    <rect width="1000" height="240" :fill="paint('vignette')" pointer-events="none" />
    <g v-if="passed && index < 7" class="mm-seal">
      <path
        d="M637 177L651 177L654 213L643 204L634 213ZM654 177H664L678 208L665 204L657 214Z"
        fill="#da5150"
        stroke="#a83340"
        stroke-width="1.7"
      />
      <circle
        cx="653"
        cy="174"
        r="20"
        fill="#186364"
        stroke="#ffc66b"
        stroke-width="3"
        stroke-dasharray="5 1"
      />
      <circle cx="653" cy="174" r="16" stroke="#f9d999" stroke-width="1.6" fill="none" />
      <path
        d="M644 174L650 180L662 167"
        stroke="#ffefae"
        stroke-width="4"
        fill="none"
        stroke-linecap="round"
        stroke-linejoin="round"
      />
    </g>
    <g class="mm-pollen" pointer-events="none">
      <circle
        v-for="n in 42"
        :key="n"
        :cx="107 + ((n * 149) % 802)"
        :cy="31 + ((n * 73) % 185)"
        :r="0.4 + (n % 4) * 0.28"
        fill="#ffeba0"
        :opacity="0.31 + (n % 6) * 0.09"
        :style="{ animationDelay: -n * 0.4 + 's' }"
      />
      <path
        v-for="n in passed || ending ? 16 : 0"
        :key="'star' + n"
        :transform="'translate(' + (310 + ((n * 137) % 390)) + ' ' + (25 + ((n * 97) % 171)) + ')'"
        d="M0 -6L1 -1L5 0L1 1L0 6L-1 1L-5 0L-1 -1Z"
        fill="#ffefb6"
      />
    </g>
    <g
      v-if="flash"
      class="mm-flash"
      pointer-events="none"
      :transform="'translate(' + flash.x + ' ' + flash.y + ')'"
    >
      <circle r="85" :fill="paint('torch')" />
      <circle r="67" fill="none" stroke="#fff7cf" stroke-width="1.7" opacity=".62" />
    </g>
  </svg>
</template>

<style scoped>
.mm-gallery {
  display: block;
  width: 100%;
  height: 100%;
  background: #1a213a;
  cursor: crosshair;
  touch-action: pan-y;
}
.mm-flash {
  mix-blend-mode: screen;
}
@media (prefers-reduced-motion: no-preference) {
  .mm-pollen circle {
    animation: mm-float 5.9s ease-in-out infinite alternate;
  }
  .mm-pollen path {
    animation: mm-light 1.2s infinite alternate;
  }
  .mm-develop {
    animation: mm-reveal 0.9s ease;
  }
  .mm-insert {
    animation: mm-slide 0.4s ease-out;
  }
  .mm-file,
  .mm-box,
  .mm-enclosure {
    transition: transform 0.35s ease;
  }
  .mm-cart {
    transition: transform 0.65s ease-in-out;
  }
  .mm-seal {
    animation: mm-press 0.35s ease-out;
    transform-origin: 653px 174px;
  }
}
@keyframes mm-reveal {
  from {
    opacity: 0.1;
    filter: sepia(1) brightness(0.5);
  }
}
@keyframes mm-slide {
  from {
    transform: translateY(-27px);
    opacity: 0;
  }
}
@keyframes mm-press {
  from {
    transform: rotate(-20deg) scale(1.5);
    opacity: 0;
  }
}
@keyframes mm-float {
  to {
    transform: translate(15px, -20px);
    opacity: 0.13;
  }
}
@keyframes mm-light {
  to {
    opacity: 0.18;
  }
}
</style>
