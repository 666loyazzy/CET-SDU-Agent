<script setup lang="ts">
import { computed } from 'vue'
import type { StageProps, StageEvents } from './stageKit'
import ClockScene from './clockworkParts/ClockScene.vue'
import ClockGlyph from './clockworkParts/ClockGlyph.vue'
import ClockGear from './clockworkParts/ClockGear.vue'

const props = defineProps<StageProps>()
const emit = defineEmits<StageEvents>()

const trays = [
  ['素描簿', '抽出画页', '口信显影'],
  ['桥上三声', '重放三声', '寄存票已取回'],
  ['车站寄存处', '打开双柜', '证物已取出'],
  ['放映镜', '校准镜片', '合照已显影'],
  ['打孔纸带', '拼接纸带', '旋律已接通'],
  ['双轨留声机', '落下唱针', '原声已分离'],
  ['归档记录', '撤销这一步', '声部已复原'],
  ['八音盒', '启动合唱', '合唱已响起'],
  ['午夜钟盘', '拨过午夜', '时间已重启']
] as const

const tray = computed(() => trays[props.index])
const needed = computed(() => props.data.answer.length)
const full = computed(() => props.selected.length === needed.value)
const ordered = computed(() => props.stage.kind === 'order')
const single = computed(() => props.stage.kind === 'pick')
const slotLabels = computed(() =>
  Array.from({ length: needed.value }, (_, n) => props.data.options[props.selected[n]])
)
const instruction = computed(() => {
  if (props.passed) return tray.value[2]
  if (single.value) return '单选 · 点按可切换'
  if (full.value) return '点槽位可撤回'
  return ordered.value ? '依次装入 · 再点撤回' : '选取两件 · 顺序不限'
})
const number = (id: number) => props.selected.indexOf(id) + 1
</script>

<template>
  <ClockScene
    v-if="mode === 'scene'"
    :index="index"
    :passed="passed"
    :order="order"
    :selected="selected"
    :stage="stage"
    :ending="ending"
  />
  <section
    v-else
    class="cw-workshop"
    :class="['cw-level-' + index, { 'cw-passed': passed }]"
    :aria-label="tray[0]"
  >
    <div class="cw-tray">
      <header class="cw-label">
        <strong>{{ tray[0] }}</strong>
        <span>{{ instruction }}</span>
        <b>{{ selected.length }} / {{ needed }}</b>
      </header>
      <div
        v-if="!single"
        class="cw-rack"
        :class="{ 'cw-strip': index === 4 }"
        :style="{ '--cw-count': needed }"
        aria-live="polite"
        aria-atomic="true"
      >
        <button
          v-for="(slot, i) in slotLabels"
          :key="i"
          type="button"
          :disabled="!slot || passed"
          :aria-label="
            (ordered ? '第' + (i + 1) + '位，' : '') +
            (slot ? (passed ? '' : '撤回') + slot : '空位')
          "
          :data-remove-id="selected[i]"
          @click="emit('choose', selected[i])"
          class="cw-slot"
          :class="{ 'cw-filled': !!slot }"
        >
          <span class="cw-nut" aria-hidden="true">{{ ordered ? i + 1 : slot ? '✓' : '＋' }}</span>
          <span v-if="slot" class="cw-memory" :key="slot">{{ slot }}</span>
          <span v-else class="cw-empty">{{ ordered ? '待装' : '空位' }}</span>
        </button>
      </div>
      <div
        :key="errors"
        class="cw-parts"
        :class="{ 'cw-jam': errors > 0 && !passed }"
        :style="{ '--cw-size': order.length }"
        role="group"
        :aria-label="stage.task"
      >
        <button
          v-for="id in order"
          :key="id"
          type="button"
          :data-option-id="id"
          class="cw-part"
          :class="{ 'cw-in': number(id) }"
          :aria-pressed="!!number(id)"
          :aria-label="data.options[id] + (ordered && number(id) ? '，第' + number(id) + '位' : '')"
          :disabled="passed || (!single && full && !number(id))"
          @click="emit('choose', id)"
        >
          <span class="cw-face" aria-hidden="true">
            <svg viewBox="-40 -40 80 80" class="cw-emblem">
              <template v-if="index === 0">
                <path
                  d="M-36 -36H36V30L27 36H-36Z"
                  fill="#ffecbd"
                  stroke="#ad7546"
                  stroke-width="1.4"
                />
                <path d="M-32 -26H32M-32 24H32M-27 29H26" stroke="#ce9f6c" stroke-width="1.4" />
              </template>
              <template v-else-if="index === 1">
                <circle r="34" fill="#db9652" stroke="#593526" stroke-width="2" />
                <circle r="30" fill="#ffebba" stroke="#883e2d" stroke-width="1.6" />
              </template>
              <template v-else-if="index === 2">
                <path
                  d="M-31 -32H31V5Q29 24 0 34Q-29 24 -31 5Z"
                  fill="#203b44"
                  stroke="#ffc570"
                  stroke-width="2"
                />
              </template>
              <template v-else-if="index === 3 || index === 8">
                <g class="cw-rotor">
                  <ClockGear :teeth="18" color="#d09148" transform="scale(.78)" />
                </g>
                <circle r="28" fill="#143648" stroke="#ffd88c" stroke-width="2" />
              </template>
              <template v-else-if="index === 4">
                <path
                  v-for="n in 9"
                  :key="n"
                  :d="'M' + (n - 5) * 8 + ' -35v5m0 60v5'"
                  stroke="#724733"
                  stroke-width="4"
                />
              </template>
              <template v-else-if="index === 5">
                <ellipse cy="22" rx="29" ry="9" fill="#1c252a" stroke="#c98b52" stroke-width="2" />
                <path
                  v-if="number(id)"
                  d="M-24 -15Q-31 -9 -26 0M24 -15Q31 -9 26 0 M-30 -19Q-39 -10 -32 4M30 -19Q39 -10 32 4"
                  stroke="#ffe1a2"
                  fill="none"
                  stroke-width="2.5"
                />
              </template>
              <template v-else-if="index === 7">
                <circle r="33" fill="#f1c279" stroke="#824330" stroke-width="2.5" />
                <circle r="29" fill="#fff0c8" stroke="#b88549" stroke-width="1.5" />
              </template>
              <ClockGlyph
                :index="index"
                :option="id"
                :active="!!number(id)"
                :transform="
                  index === 0 ? 'scale(1.18)' : index === 5 ? 'translate(0 -4) scale(1.15)' : ''
                "
              />
            </svg>
          </span>
          <span class="cw-text">{{ data.options[id] }}</span>
          <i v-if="number(id)" class="cw-check" aria-hidden="true">{{
            ordered ? number(id) : '✓'
          }}</i>
        </button>
      </div>
      <footer class="cw-levers">
        <button
          class="cw-clear"
          type="button"
          :disabled="passed || !selected.length"
          @click="emit('clear')"
        >
          复位
        </button>
        <span aria-hidden="true" class="cw-shaft"></span>
        <button
          class="cw-submit"
          type="button"
          data-submit
          :disabled="!full || passed"
          @click="emit('submit')"
        >
          <svg viewBox="-52 -52 104 104" aria-hidden="true"><ClockGear :teeth="12" /></svg>
          {{ passed ? '已完成' : tray[1] }}
        </button>
      </footer>
    </div>
  </section>
</template>

<style scoped>
.cw-workshop {
  container-type: inline-size;
  min-width: 0;
  width: 100%;
  --cw-cream: light-dark(#fff6de, #ffedcb);
  --cw-wood: light-dark(#653628, #341f1c);
  --cw-steel: light-dark(#194654, #113543);
}
.cw-workshop * {
  box-sizing: border-box;
}
.cw-tray {
  position: relative;
  display: grid;
  gap: 13px;
  padding: 13px clamp(12px, 3.8cqi, 26px) 15px;
  isolation: isolate;
  border: 2px solid #683521;
  border-radius: 15px;
  background:
    radial-gradient(ellipse at 48% 0, #39647470, transparent 75%),
    linear-gradient(160deg, var(--cw-steel), #142d35 90%);
  box-shadow:
    inset 0 0 0 1.5px #e2a65e,
    inset 0 0 0 5px #7d492f,
    inset 0 0 0 6px #c8985d,
    inset 0 0 28px #0e161cc4,
    0 3px 0 var(--cw-wood);
  color: var(--cw-cream);
}
.cw-tray::before,
.cw-tray::after {
  content: '';
  position: absolute;
  inset-inline: 7px;
  top: 7px;
  height: 7px;
  background:
    radial-gradient(
      circle at 3.5px 3.5px,
      #ffeab5 0 1px,
      #a4613c 2px,
      #3b2921 3px,
      transparent 3.5px
    ),
    radial-gradient(
      circle at calc(100% - 3.5px) 3.5px,
      #ffeab5 0 1px,
      #a4613c 2px,
      #3b2921 3px,
      transparent 3.5px
    );
  pointer-events: none;
}
.cw-tray::after {
  top: auto;
  bottom: 7px;
}
.cw-tray button {
  font: inherit;
  line-height: 1.4;
  margin: 0;
  cursor: pointer;
  min-width: 0;
  appearance: none;
  -webkit-tap-highlight-color: transparent;
  transition:
    transform 0.18s ease,
    box-shadow 0.18s ease,
    filter 0.18s ease;
}
.cw-tray button:disabled {
  cursor: default;
}
.cw-tray button:focus-visible {
  outline: 3px solid #85ddff;
  outline-offset: 3px;
}
.cw-label {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  font-size: 13px;
  padding: 0 3px;
}
.cw-label strong {
  font-size: 15px;
  letter-spacing: 0.06em;
  color: #ffcf7d;
}
.cw-label span {
  color: #e7f3ee;
}
.cw-label b {
  font-variant-numeric: tabular-nums;
  margin-left: auto;
  color: #ffdc96;
  font-size: 14px;
}
.cw-parts,
.cw-rack {
  display: grid;
  gap: clamp(8px, 2cqi, 18px);
  grid-template-columns: repeat(var(--cw-size), minmax(0, 1fr));
}
.cw-rack {
  position: relative;
  grid-template-columns: repeat(var(--cw-count), minmax(0, 1fr));
  gap: 12px;
  background: #0a202c;
  box-shadow:
    inset 0 1px 6px #0008,
    0 1px 0 #50737d;
  padding: 7px;
  border-radius: 9px;
}
.cw-rack .cw-slot {
  position: relative;
  z-index: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  min-height: 36px;
  padding: 2px;
  background: transparent;
  color: #becfcf;
  border: 1px dashed #739099;
  border-radius: 6px;
  font-size: 14px;
}
.cw-slot + .cw-slot::before {
  content: '';
  position: absolute;
  right: calc(100% + 1px);
  width: 12px;
  height: 3px;
  background: #ce9050;
}
.cw-nut {
  flex: none;
  display: inline-grid;
  place-items: center;
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: #314959;
  color: #ffe9ad;
  font: 700 13px/1 system-ui;
}
.cw-rack .cw-slot.cw-filled {
  color: #3a291d;
  border: 1px solid #ffdb9b;
  background: linear-gradient(#fff1cc, #f0b868);
  font-weight: 700;
}
.cw-filled .cw-nut {
  background: #7c402a;
}
.cw-strip {
  border-radius: 4px;
}
.cw-rack.cw-strip .cw-slot {
  border-radius: 2px;
}
.cw-memory {
  animation: cw-clip 0.22s ease-out;
}
.cw-part {
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 4px;
  padding: 9px 3px;
  isolation: isolate;
  min-height: 72px;
  border: 1.5px solid #ad7142;
  border-radius: 10px;
  background: linear-gradient(#fff1cb, #ecc78b);
  color: #462815;
  box-shadow:
    inset 0 0 0 2px #ffdf9a,
    0 3px 0 #603123,
    0 5px 5px #0919228a;
}
.cw-part .cw-text {
  font-size: clamp(14px, 2.7cqi, 16px);
  line-height: 1.4;
  font-weight: 650;
}
.cw-face {
  display: block;
  width: min(100%, clamp(58px, 13cqi, 86px));
  aspect-ratio: 1;
  transition: transform 0.3s ease;
}
.cw-emblem {
  display: block;
  width: 100%;
  height: 100%;
  overflow: visible;
  filter: drop-shadow(0 2px 1px #30171236);
}
.cw-check {
  position: absolute;
  right: -4px;
  top: -6px;
  display: grid;
  place-items: center;
  min-width: 25px;
  height: 25px;
  border-radius: 50%;
  font: bold normal 15px/1 system-ui;
  background: #036959;
  color: #fff9dc;
  border: 2px solid #b4ffe0;
  box-shadow: 0 2px 6px #2822246e;
  animation: cw-clip 0.23s ease;
}
.cw-level-0 .cw-part {
  border-radius: 3px;
  background: repeating-linear-gradient(0deg, transparent 0 15px, #c5984738 16px 17px), #ffedc5;
}
.cw-level-0 .cw-part:nth-child(odd) {
  transform: rotate(-1.5deg);
}
.cw-level-0 .cw-part:nth-child(even) {
  transform: rotate(1.5deg);
}
.cw-level-0 .cw-in .cw-face {
  transform: scale(1.07) rotate(-5deg);
}
.cw-level-1 .cw-part {
  border-radius: 25px 25px 7px 7px;
  background: linear-gradient(90deg, #ad6839, #f9ce81 14%, #f6d392 70%, #c68c52);
  box-shadow:
    inset 0 -6px 0 #a76036,
    0 4px 0 #442629;
  padding-bottom: 14px;
}
.cw-level-1 .cw-in .cw-face {
  animation: cw-jingle 0.4s ease-out;
}
.cw-level-2 .cw-part,
.cw-level-5 .cw-part {
  background: linear-gradient(140deg, #356476, #20334b);
  color: #fff0cc;
  border-color: #c19353;
  box-shadow:
    0 3px 0 #0a1f2d,
    inset 0 0 0 3px #102332,
    inset 0 0 0 4px #bd9159;
}
.cw-level-2 .cw-part {
  perspective: 170px;
  padding-bottom: 12px;
  border-radius: 4px;
}
.cw-level-2 .cw-part::after {
  content: '';
  margin-top: 3px;
  width: 25%;
  height: 5px;
  border: 1px solid #efb879;
  background: #bf7a42;
  box-shadow: 0 2px 3px #181d21;
}
.cw-level-2 .cw-in .cw-face {
  transform-origin: left center;
  transform: rotateY(-26deg) translateX(2px);
}
.cw-level-3 .cw-part,
.cw-level-8 .cw-part {
  border-radius: 74px 74px 13px 13px;
  background: linear-gradient(155deg, #935935, #552f29 54%, #492c29);
  color: #ffeabc;
  box-shadow:
    0 3px 0 #331b16,
    inset 0 0 0 2px #dfaa62;
}
.cw-level-3 .cw-text {
  font:
    700 clamp(15px, 3.7cqi, 19px)/1.25 ui-monospace,
    monospace;
  letter-spacing: 0.04em;
}
.cw-level-8 .cw-rotor,
.cw-level-3 .cw-rotor {
  transition: transform 0.75s cubic-bezier(0.21, 0.74, 0.24, 1.19);
}
.cw-level-8 .cw-in .cw-rotor,
.cw-level-3 .cw-in .cw-rotor {
  transform: rotate(155deg);
}
.cw-level-4 .cw-part {
  border-radius: 2px;
  background: linear-gradient(87deg, #ddb06d, #fff0ca 23%, #ffdfa1 90%, #cf8d52);
  border-inline: 2px dashed #a47640;
}
.cw-level-4 .cw-in .cw-face {
  transform: translateY(-3px);
}
.cw-level-5 .cw-part {
  border-radius: 12px 12px 30px 30px;
}
.cw-level-5 .cw-in .cw-face {
  transform: translateY(-4px);
}
.cw-level-6 .cw-parts {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}
.cw-level-6 .cw-part {
  flex-direction: row;
  justify-content: start;
  gap: 8px;
  border-radius: 4px;
  text-align: left;
  padding: 8px 12px;
  min-height: 60px;
  background: linear-gradient(90deg, #c88947 5px, #fbe8bc 5px);
}
.cw-level-6 .cw-face {
  flex: 0 0 clamp(42px, 8cqi, 63px);
}
.cw-level-6 .cw-in .cw-face {
  transform: rotate(-13deg);
}
.cw-level-6 .cw-in .cw-text {
  text-decoration: underline #943522 2px;
  text-underline-offset: 4px;
}
.cw-level-7 .cw-part {
  background: linear-gradient(140deg, #9e573a, #542728);
  color: #ffedc8;
  box-shadow:
    0 4px 0 #281d22,
    inset 0 0 0 2px #d7984d;
}
.cw-level-7 .cw-in .cw-face {
  transform: rotate(8deg);
}
.cw-parts .cw-part.cw-in {
  transform: translateY(2px);
  border-color: #bcfdd1;
  box-shadow:
    0 0 0 2px #5bd6bc,
    0 0 17px #42c9bb54,
    inset 0 0 0 3px #12766b;
}
.cw-parts .cw-part:disabled:not(.cw-in) {
  filter: grayscale(0.65) brightness(0.78);
}
.cw-passed .cw-in .cw-check {
  background: #92501e;
  color: #fff8d5;
  border-color: #ffd984;
}
.cw-passed .cw-part.cw-in {
  box-shadow:
    0 0 0 2px #ffcf67,
    0 0 16px #ffc55f77;
  border-color: #fff2bb;
}
.cw-levers {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-top: 2px;
}
.cw-levers button {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 7px;
  padding: 8px clamp(12px, 3.5cqi, 24px);
  border-radius: 8px;
  min-height: 42px;
  font-size: 15px;
  font-weight: 650;
}
.cw-clear {
  background: #1b3541;
  color: #ffebc5;
  border: 1px solid #c0995f;
}
.cw-shaft {
  flex: 1;
  min-width: 0;
  height: 4px;
  border-block: 1px solid #957347;
  background: #432a25;
}
.cw-submit {
  background: linear-gradient(#ffeaad, #f1ac54);
  color: #472814;
  box-shadow: 0 3px 0 #81402c;
  border: 1px solid #fff3b7;
}
.cw-submit svg {
  height: 22px;
  width: 22px;
}
.cw-submit:enabled svg {
  animation: cw-crank 7s linear infinite;
}
.cw-levers button:disabled {
  box-shadow: none;
  opacity: 0.62;
}
.cw-passed .cw-submit {
  opacity: 1 !important;
  background: #154f4e;
  color: #ffefbc;
}
.cw-jam {
  animation: cw-stall 0.32s ease-in-out;
}
@keyframes cw-clip {
  from {
    opacity: 0;
    transform: scale(0.7) translateY(-3px);
  }
}
@keyframes cw-stall {
  25%,
  75% {
    transform: translateX(-3px);
  }
  50% {
    transform: translateX(3px);
  }
}
@keyframes cw-crank {
  to {
    transform: rotate(360deg);
  }
}
@keyframes cw-jingle {
  20% {
    transform: rotate(-12deg);
  }
  65% {
    transform: rotate(9deg);
  }
}
@media (hover: hover) {
  .cw-rack .cw-filled:enabled:hover {
    transform: translateY(-2px);
    filter: brightness(1.08);
  }
  .cw-tray button.cw-part:enabled:hover {
    filter: brightness(1.08);
    transform: translateY(-2px);
  }
  .cw-levers button:enabled:hover {
    filter: brightness(1.1);
    transform: translateY(-1px);
  }
}
@container (max-width:470px) {
  .cw-label {
    gap: 3px 6px;
    font-size: 12px;
  }
  .cw-label strong {
    font-size: 14px;
  }
  .cw-label b {
    font-size: 13px;
  }
  .cw-tray {
    gap: 11px;
  }
  .cw-workshop:not(.cw-level-8) .cw-parts {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 11px;
  }
  .cw-workshop.cw-level-6 .cw-parts {
    grid-template-columns: 1fr;
    gap: 9px;
  }
  .cw-level-6 .cw-part {
    padding-block: 3px;
    min-height: 50px;
  }
  .cw-part {
    padding-block: 6px;
    gap: 2px;
  }
  .cw-rack {
    padding: 5px;
    gap: 7px;
  }
  .cw-rack .cw-slot {
    min-height: 44px;
    gap: 2px;
    line-height: 1.3;
    font-size: 13px;
    flex-direction: column;
    padding: 2px;
  }
  .cw-slot + .cw-slot::before {
    width: 7px;
  }
  .cw-nut {
    width: 17px;
    height: 17px;
    font-size: 12px;
  }
  .cw-level-8 .cw-face {
    width: 95%;
  }
}
@container (min-width:350px) and (max-width:470px) {
  .cw-level-0 .cw-part,
  .cw-level-1 .cw-part,
  .cw-level-2 .cw-part,
  .cw-level-4 .cw-part,
  .cw-level-5 .cw-part,
  .cw-level-7 .cw-part {
    flex-direction: row;
    gap: 5px;
  }
  .cw-level-2 .cw-part::after {
    display: none;
  }
}
@media (prefers-reduced-motion: reduce) {
  .cw-tray * {
    animation: none !important;
    transition: none !important;
  }
}
</style>
