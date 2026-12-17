<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import type { StageEvents, StageProps } from './stageKit'
import Artifact from './museumParts/Artifact.vue'
import Room from './museumParts/Room.vue'
import { actions, exhibit, prompts, rooms, seasonId, seasons } from './museumParts/exhibits'

const props = defineProps<StageProps>()
const emit = defineEmits<StageEvents>()
const count = computed(() => props.data.answer.length)
const full = computed(() => props.selected.length === count.value)
const sequence = computed(() => props.stage.kind === 'order')
const inspected = ref(false)
const position = (id: number) => props.selected.indexOf(id)
const chosen = (id: number) => position(id) >= 0
const locked = (id: number) =>
  props.passed || (full.value && props.stage.kind !== 'pick' && !chosen(id))
const status = computed(() => {
  if (props.passed) return '已完成'
  if (sequence.value) return full.value ? '点已选项可移除' : '依次点选'
  if (props.stage.kind === 'multi') return full.value ? '点已选项可撤下' : '可多选'
  return '单选'
})

// Review just the player's own cue sheet, never a predefined solution.
const cue = ref(-1)
let playback: ReturnType<typeof setTimeout> | undefined
function stop() {
  clearTimeout(playback)
  cue.value = -1
}
function preview() {
  if (cue.value >= 0) return stop()
  function advance() {
    cue.value++
    if (cue.value >= props.selected.length) return stop()
    playback = setTimeout(advance, 1100)
  }
  advance()
}
watch(() => [props.index, props.passed, props.selected.join(',')], stop)
onBeforeUnmount(stop)

function panLens(event: PointerEvent) {
  if (!inspected.value) return
  const view = event.currentTarget as HTMLElement
  const rect = view.getBoundingClientRect()
  const offset = (v: number) => Math.min(94, Math.max(6, 100 * v)) + '%'
  view.style.setProperty('--mm-x', offset((event.clientX - rect.x) / rect.width))
  view.style.setProperty('--mm-y', offset((event.clientY - rect.y) / rect.height))
}
function centerLens(event: PointerEvent) {
  const view = event.currentTarget as HTMLElement
  view.style.removeProperty('--mm-x')
  view.style.removeProperty('--mm-y')
}
</script>

<template>
  <Room v-if="mode === 'scene'" v-bind="props" />
  <section
    v-else
    class="mm-board"
    :class="['mm-level-' + index, { 'mm-inspect': inspected, 'mm-complete': passed }]"
    :aria-label="rooms[index]"
  >
    <header class="mm-tools">
      <div class="mm-label">
        <svg viewBox="0 0 28 28" aria-hidden="true">
          <circle cx="14" cy="14" r="12" stroke="currentColor" fill="none" />
          <path
            d="M15 5C5 7 5 23 18 22Q22 21 23 17C14 21 9 11 15 5ZM19 6L20 10L24 11L20 12L19 16L18 12L14 11L18 10Z"
            fill="currentColor"
          />
        </svg>
        <div>
          <strong>{{ rooms[index] }}</strong
          ><span>{{ prompts[index] }}</span>
        </div>
      </div>
      <button
        v-if="!sequence"
        type="button"
        class="mm-tool"
        :aria-pressed="inspected"
        @click="inspected = !inspected"
      >
        <svg viewBox="0 0 20 20" aria-hidden="true">
          <circle cx="8" cy="8" r="6" />
          <path d="M12 12L18 18M5 8H11" />
          <path v-if="!inspected" d="M8 5V11" />
        </svg>
        {{ inspected ? '还原' : '放大' }}
      </button>
      <button
        v-else
        class="mm-tool"
        type="button"
        :disabled="!selected.length"
        :aria-pressed="cue >= 0"
        @click="preview"
      >
        <svg viewBox="0 0 20 20" aria-hidden="true">
          <path v-if="cue >= 0" d="M5 4V16M14 4V16" stroke-width="3" />
          <path v-else d="M4 3L16 10L4 17Z" />
        </svg>
        {{ cue >= 0 ? '停止' : '预演' }}
      </button>
    </header>
    <div v-if="sequence" class="mm-track" aria-live="polite">
      <div
        v-for="n in count"
        :key="n"
        class="mm-station"
        :class="{
          'mm-filled': n <= selected.length,
          'mm-next': n === selected.length + 1,
          'mm-cue': cue === n - 1
        }"
      >
        <b>{{ n }}</b>
        <span v-if="n <= selected.length">{{ data.options[selected[n - 1]] }}</span>
        <span v-else>{{ index === 4 ? '待停靠' : index === 1 ? '待插入' : '待安排' }}</span>
      </div>
    </div>
    <div
      class="mm-rack"
      :class="{ 'mm-three': order.length === 3 }"
      role="group"
      :aria-label="prompts[index]"
    >
      <button
        v-for="(id, n) in order"
        :key="id"
        type="button"
        class="mm-option"
        :data-option-id="id"
        :class="{ 'mm-chosen': chosen(id), 'mm-cue': cue >= 0 && position(id) === cue }"
        :style="{ '--mm-season': seasons[seasonId(props, id)] }"
        :disabled="locked(id)"
        :aria-pressed="chosen(id)"
        :aria-label="
          data.options[id] + (sequence && chosen(id) ? '，第' + (position(id) + 1) + '步' : '')
        "
        @click="emit('choose', id)"
      >
        <span
          class="mm-image"
          @pointermove="panLens"
          @pointerleave="centerLens"
          @pointercancel="centerLens"
        >
          <span class="mm-base" aria-hidden="true"></span>
          <Artifact
            :kind="exhibit(props, id)"
            :season="seasonId(props, id)"
            :marked="chosen(id)"
            :active="cue >= 0 ? cue === position(id) : chosen(id)"
            :inspection="index === 3"
            :advanced="book === 'cet6'"
          />
          <i
            v-if="index === 5"
            class="mm-ruler"
            aria-hidden="true"
            :style="{ width: Number(data.options[id].match(/\d+/)?.[0]) * 1.7 + '%' }"
          ></i>
          <i v-if="index === 6" class="mm-ticket" aria-hidden="true"></i>
        </span>
        <span class="mm-name">{{ data.options[id] }}</span>
        <span class="mm-mark" aria-hidden="true">
          <template v-if="sequence && chosen(id)">{{ position(id) + 1 }}</template>
          <svg v-else-if="chosen(id)" viewBox="0 0 16 16">
            <path
              d="M3 8L6 11L13 4"
              fill="none"
              stroke="currentColor"
              stroke-width="2.4"
              stroke-linecap="round"
              stroke-linejoin="round"
            />
          </svg>
          <template v-else>{{ sequence ? '+' : String(n + 1).padStart(2, '0') }}</template>
        </span>
      </button>
    </div>
    <footer class="mm-footer">
      <div class="mm-status" aria-live="polite">
        <b>{{ selected.length }} / {{ count }}</b>
        <span>{{ status }}</span>
      </div>
      <button
        type="button"
        class="mm-clear"
        :disabled="!selected.length || passed"
        @click="emit('clear')"
      >
        <svg viewBox="0 0 20 20" aria-hidden="true"><path d="M4 2V8H10M4 8A7 7 0 1 1 5 15" /></svg
        >重置
      </button>
      <button
        type="button"
        class="mm-submit"
        data-submit
        :disabled="!full || passed"
        @click="emit('submit')"
      >
        <svg viewBox="0 0 20 20" aria-hidden="true">
          <path v-if="passed" d="M3 9L8 14L17 5" />
          <path
            v-else
            d="M3 18H17M7 5C7 1 13 1 13 5Q13 6 12 8V10Q17 10 17 14H3Q3 10 8 10V8Q7 6 7 5Z"
          />
        </svg>
        {{ passed ? '已归档' : actions[index] }}
      </button>
    </footer>
  </section>
</template>

<style scoped>
.mm-board {
  --mm-ink: light-dark(#392937, #fff1cd);
  --mm-muted: light-dark(#765744, #c8b49f);
  --mm-trim: light-dark(#d8bc94, #775746);
  --mm-station: light-dark(#fffaeb, #1b2636);
  --mm-sea: light-dark(#11625f, #184e56);
  --mm-strong: light-dark(#125957, #97e6cf);
  --mm-glow: light-dark(#eef8eb, #223e43);
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 10px;
  padding: 12px;
  border: 1px solid var(--mm-trim);
  border-radius: 15px;
  background: light-dark(#f6ecd7, #2c2932);
  box-shadow: inset 0 0 0 3px light-dark(#fff9eb, #393540);
  container-type: inline-size;
  font: inherit;
  line-height: 1.45;
  color: var(--mm-ink);
}
.mm-board,
.mm-board * {
  box-sizing: border-box;
}
.mm-board button {
  appearance: none;
  min-width: 0;
  color: inherit;
  font: inherit;
  border: none;
  border-radius: 8px;
  margin: 0;
  padding: 0;
  background: none;
  touch-action: manipulation;
  -webkit-tap-highlight-color: transparent;
}
.mm-board button:enabled {
  cursor: pointer;
}
.mm-board button:disabled {
  cursor: default;
}
.mm-board button:focus-visible {
  outline: 3px solid var(--mm-strong);
  outline-offset: 3px;
}
.mm-tools,
.mm-label,
.mm-footer,
.mm-status,
.mm-tools .mm-tool,
.mm-footer button {
  display: flex;
  align-items: center;
}
.mm-tools,
.mm-footer {
  justify-content: space-between;
  gap: 8px;
}
.mm-label {
  gap: 9px;
}
.mm-label svg {
  width: 29px;
  height: 29px;
  color: var(--mm-muted);
  flex-shrink: 0;
}
.mm-label div {
  display: flex;
  align-items: baseline;
  flex-wrap: wrap;
  gap: 0 10px;
}
.mm-label strong {
  font-family: var(--cet-serif, 'Songti SC', serif);
  font-size: 17px;
  letter-spacing: 0.05em;
}
.mm-label span,
.mm-status {
  font-size: 13px;
  color: var(--mm-muted);
}
.mm-tools .mm-tool,
.mm-footer button {
  display: inline-flex;
  gap: 5px;
  padding: 7px 11px;
  border: 1px solid var(--mm-trim);
  background: var(--mm-station);
  font-size: 14px;
  font-weight: 600;
  min-height: 38px;
  flex-shrink: 0;
  justify-content: center;
}
.mm-tools button svg,
.mm-footer button svg {
  width: 17px;
  height: 17px;
  fill: none;
  stroke: currentColor;
  stroke-width: 1.9;
  stroke-linecap: round;
  stroke-linejoin: round;
}
.mm-tools .mm-tool[aria-pressed='true'] {
  color: #f8ebc8;
  background: var(--mm-sea);
  border-color: var(--mm-sea);
}
.mm-track {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 20px;
}
.mm-station {
  position: relative;
  display: flex;
  align-items: center;
  gap: 6px;
  justify-content: center;
  min-height: 36px;
  padding: 4px 3px;
  font-size: 14px;
  color: var(--mm-muted);
  background: var(--mm-station);
  border: 1px dashed var(--mm-trim);
  border-radius: 6px;
}
.mm-station:not(:last-child)::after {
  content: '→';
  position: absolute;
  left: 100%;
  font-size: 16px;
  width: 22px;
  text-align: center;
  color: var(--mm-muted);
}
.mm-station b {
  width: 20px;
  height: 20px;
  display: grid;
  place-items: center;
  border-radius: 50%;
  font: 600 12px/1 var(--cet-mono, monospace);
  background: var(--mm-trim);
  color: var(--mm-ink);
}
.mm-station.mm-filled,
.mm-station.mm-next {
  border-color: var(--mm-strong);
}
.mm-station.mm-filled {
  border-style: solid;
  background: var(--mm-glow);
  color: var(--mm-strong);
  font-weight: 700;
}
.mm-station.mm-filled b {
  background: var(--mm-sea);
  color: #fff7d6;
}
.mm-station.mm-cue {
  background: #fae4a3;
  color: #3a2934;
  border-color: #a35a35;
  box-shadow: 0 0 8px #db9837;
}
.mm-rack {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 10px;
  isolation: isolate;
}
.mm-rack.mm-three {
  grid-template-columns: repeat(3, minmax(0, 1fr));
}
.mm-board .mm-option {
  position: relative;
  display: grid;
  grid-template-rows: auto 1fr;
  overflow: hidden;
  border: 1.5px solid var(--mm-trim);
  background: var(--mm-station);
  box-shadow: 0 2px 0 light-dark(#824a2828, #100d1652);
}
.mm-image {
  position: relative;
  display: grid;
  place-items: center;
  width: 100%;
  height: clamp(84px, 15cqi, 119px);
  overflow: hidden;
  isolation: isolate;
  background: radial-gradient(ellipse at 50% 100%, #3b5668, #1d283e);
}
.mm-image .mm-relic {
  position: absolute;
  height: 84%;
  width: 88%;
  max-width: 190px;
  overflow: visible;
  transform-origin: var(--mm-x, 50%) var(--mm-y, 50%);
}
.mm-mark {
  position: absolute;
  top: 5px;
  left: 5px;
  width: 24px;
  height: 24px;
  display: grid;
  place-items: center;
  color: #ffecb7;
  background: #282337e0;
  border-radius: 50%;
  border: 1px solid #fddea398;
  font: 600 11px/1 var(--cet-mono, monospace);
}
.mm-mark svg {
  height: 18px;
  width: 18px;
}
.mm-board .mm-chosen .mm-mark {
  color: #1f2337;
  background: #ffda77;
  border-color: #fff3bb;
  font-size: 15px;
  box-shadow: 0 0 0 2px #54383660;
}
.mm-name {
  display: grid;
  place-items: center;
  min-height: 38px;
  font-size: 15px;
  line-height: 1.35;
  font-weight: 600;
  padding: 7px 3px;
  overflow-wrap: anywhere;
}
.mm-board .mm-chosen {
  border-color: var(--mm-sea);
  box-shadow: 0 0 0 2px var(--mm-sea);
}
.mm-board .mm-chosen .mm-name {
  background: var(--mm-sea);
  color: #fff6dc;
}
.mm-board .mm-chosen .mm-image {
  box-shadow: inset 0 0 0 2px #f5c66d;
}
.mm-board .mm-option:disabled:not(.mm-chosen) .mm-image {
  filter: saturate(0.55);
}
.mm-board .mm-option.mm-cue {
  box-shadow:
    0 0 0 3px #e8b54f,
    0 0 12px #ffbf50;
}
.mm-board .mm-option.mm-cue .mm-image {
  background: radial-gradient(ellipse at 50% 90%, #fff9d0, #bc763d);
}
.mm-status {
  gap: 8px;
  flex: 1;
  flex-wrap: wrap;
}
.mm-status b {
  color: var(--mm-strong);
  font-size: 15px;
  font-variant-numeric: tabular-nums;
}
.mm-footer .mm-clear {
  border-color: transparent;
  background: transparent;
  color: var(--mm-muted);
}
.mm-footer .mm-submit {
  background: var(--mm-sea);
  color: #fff6df;
  border-color: var(--mm-sea);
  min-height: 40px;
  padding-inline: 16px;
}
.mm-footer .mm-submit:disabled:not(.mm-complete *) {
  background: light-dark(#dfd5c2, #434353);
  color: light-dark(#716351, #d1c7bd);
  border-color: transparent;
}
.mm-footer .mm-clear:disabled,
.mm-tools .mm-tool:disabled {
  opacity: 0.58;
}
.mm-level-0 .mm-image {
  background:
    repeating-linear-gradient(90deg, #db9f60 0 5px, transparent 5px 11px) center top 4px/100% 4px
      no-repeat,
    repeating-linear-gradient(90deg, #db9f60 0 5px, transparent 5px 11px) center bottom 4px/100% 4px
      no-repeat,
    radial-gradient(ellipse, #894d42, #312432);
}
.mm-level-0 .mm-relic {
  height: 77%;
  filter: sepia(0.45) brightness(0.88);
}
.mm-level-0 .mm-option:nth-child(odd) .mm-relic {
  transform: rotate(-3deg);
}
.mm-level-0 .mm-option:nth-child(even) .mm-relic {
  transform: rotate(3deg);
}
.mm-level-0 .mm-option.mm-chosen .mm-relic {
  filter: none;
  transform: none;
}
.mm-level-1 .mm-image {
  background:
    linear-gradient(90deg, #57333580, transparent 6%, transparent 94%, #57333580),
    linear-gradient(
      #5c3134 4%,
      #ca8957 5% 8%,
      #3e323a 9% 11%,
      transparent 12% 89%,
      #653738 90%,
      #9d593a 95%,
      #452534
    ),
    radial-gradient(ellipse at center, #ebe1ba, #66969d);
}
.mm-level-1 .mm-base {
  position: absolute;
  inset: 14% 8%;
  border: 1.5px solid #f9edca;
  box-shadow: 0 0 0 2px #64403a;
}
.mm-level-1 .mm-image .mm-relic {
  height: 71%;
  width: 76%;
}
.mm-level-1 .mm-image::after {
  content: '';
  position: absolute;
  inset: 14% 8%;
  background: linear-gradient(
    126deg,
    transparent 15%,
    #fff4 16% 21%,
    transparent 22% 25%,
    #fff2 26% 28%,
    transparent 29%
  );
}
.mm-level-2 .mm-image {
  background: linear-gradient(#351d2a, #87462d 70%, #522334);
}
.mm-level-2 .mm-base {
  position: absolute;
  inset: 16% 13% 2%;
  border-radius: 5px;
  background: repeating-linear-gradient(0deg, #f5e3b5 0 9px, #edd19b 9px 10px);
  box-shadow:
    0 0 0 2px #d59255,
    2px -4px 0 #d79a5e,
    -2px -7px 0 #ac6c45;
}
.mm-level-2 .mm-base::before {
  content: '';
  position: absolute;
  top: -9px;
  left: -2px;
  width: 33%;
  height: 8px;
  background: #d49755;
  border-radius: 4px 4px 0 0;
}
.mm-level-2 .mm-image .mm-relic {
  top: 15%;
  height: 65%;
}
.mm-level-2 .mm-image::after {
  content: '';
  position: absolute;
  inset: auto 4% 0;
  height: 20%;
  border: 1px solid #dfa05f;
  border-radius: 4px 4px 0 0;
  background:
    radial-gradient(ellipse at 50% 55%, #ffe697 0 8%, #815039 9% 11%, transparent 12%),
    linear-gradient(#a35332 5%, #7f3734 39%, #46212d);
}
.mm-level-2 .mm-chosen .mm-base,
.mm-level-2 .mm-chosen .mm-relic {
  translate: 0 -6%;
}
.mm-level-3 .mm-image {
  background: radial-gradient(ellipse at 50% 70%, #79a7a7, #37576a 50%, #1a243a);
}
.mm-level-3 .mm-base {
  position: absolute;
  inset: 10% 12% 8%;
  border: 1px solid #9ed9e2;
  border-top: 3px solid #e0ad65;
  border-bottom: 7px solid #d39958;
  border-radius: 7px 7px 1px 1px;
  box-shadow:
    inset 8px 0 #d4ffff1a,
    0 3px #492e34;
}
.mm-level-3 .mm-image .mm-relic {
  height: 73%;
  width: 68%;
}
.mm-level-3 .mm-base::before {
  content: '';
  position: absolute;
  inset: 0;
  background: #ffffca20;
  clip-path: polygon(42% 0, 58% 0, 100% 100%, 0 100%);
}
.mm-level-4 .mm-image {
  background: linear-gradient(#202e4b, #54677f 83%, #392e43 84%, #824e42 95%, #4d3240);
}
.mm-level-4 .mm-base {
  position: absolute;
  inset: 7% 15% 11%;
  border-radius: 75px 75px 0 0;
  background: linear-gradient(#9c694c, #f7d18a);
  border: 3px solid #9c5b40;
  box-shadow:
    0 0 0 1px #e2b778,
    inset 0 0 0 3px #5c3734;
}
.mm-level-4 .mm-image .mm-relic {
  height: 60%;
  width: 60%;
  top: 24%;
}
.mm-level-4 .mm-chosen .mm-base {
  background: radial-gradient(ellipse at center, #fffbe3, #efaf4d);
  box-shadow: 0 0 11px #ffe18b;
}
.mm-level-5 .mm-image {
  background:
    repeating-linear-gradient(90deg, #0000 0 26px, #311f2a3d 26px 28px),
    linear-gradient(#452933, #7d4433 75%, #e2a35b 76%, #8e4936 79%, #311e29 84%);
}
.mm-level-5 .mm-relic {
  height: 79%;
  top: 6%;
}
.mm-ruler {
  position: absolute;
  bottom: 6%;
  height: 9px;
  background:
    repeating-linear-gradient(90deg, #663734 0 1px, transparent 1px 10%) top left/100% 6px no-repeat,
    repeating-linear-gradient(90deg, #72482f 0 1px, transparent 1px 2%) top left/100% 3px no-repeat,
    #fee8a5;
  border-radius: 1px;
}
.mm-level-6 .mm-image {
  background: repeating-linear-gradient(
    135deg,
    #b24d3d 0 8px,
    #fee4ba 8px 16px,
    #31596d 16px 24px,
    #fee4ba 24px 32px
  );
}
.mm-level-6 .mm-base {
  position: absolute;
  inset: 5px;
  background: radial-gradient(ellipse, #fff6d9, #d7b77f);
}
.mm-ticket {
  position: absolute;
  bottom: 9px;
  right: 10px;
  width: 24px;
  height: 24px;
  border: 2px dashed var(--mm-season);
  border-radius: 50%;
  box-shadow: 0 0 0 1px var(--mm-season);
  transform: rotate(-21deg);
}
.mm-ticket::before {
  content: '';
  position: absolute;
  inset: 7px -2px;
  border-block: 2px solid var(--mm-season);
}
.mm-level-7 .mm-image {
  background: radial-gradient(ellipse at 50% 85%, #975646, #391f36 68%);
}
.mm-level-7 .mm-base {
  width: 68px;
  height: 68px;
  border-radius: 50%;
  background: radial-gradient(ellipse, #fff1c4, #d18c47);
  box-shadow:
    0 0 0 3px #713a31,
    0 0 0 5px #e1a14f,
    0 5px 0 4px #59212c;
}
.mm-level-7 .mm-image .mm-relic {
  width: 74px;
  height: 56px;
}
.mm-level-7 .mm-chosen .mm-base {
  background: #ffe89c;
  box-shadow:
    0 0 0 3px #7e513f,
    0 0 0 5px #fed675,
    0 0 18px 7px #ffba51bd;
}
.mm-board.mm-inspect .mm-image {
  cursor: zoom-in;
}
.mm-board.mm-inspect .mm-image .mm-relic {
  scale: 1.8;
  filter: none;
}
@media (hover: hover) {
  .mm-board .mm-option:hover:enabled {
    border-color: var(--mm-strong);
    translate: 0 -2px;
  }
  .mm-board .mm-tool:hover:enabled,
  .mm-board .mm-clear:hover:enabled {
    border-color: var(--mm-strong);
  }
  .mm-footer .mm-submit:hover:enabled {
    filter: brightness(1.17);
  }
}
@media (prefers-reduced-motion: no-preference) {
  .mm-image .mm-relic,
  .mm-base,
  .mm-option,
  .mm-footer button {
    transition:
      scale 0.2s ease,
      translate 0.22s ease,
      box-shadow 0.22s ease,
      filter 0.2s ease;
  }
  .mm-board .mm-option:active:enabled {
    scale: 0.965;
  }
  .mm-option.mm-chosen .mm-mark {
    animation: mm-mark-on 0.3s ease;
  }
  .mm-level-3 .mm-chosen .mm-relic {
    translate: 0 -6px;
  }
  .mm-level-0 .mm-chosen .mm-image {
    animation: mm-photoflash 0.53s ease;
  }
}
@keyframes mm-mark-on {
  from {
    scale: 0.5;
    rotate: -24deg;
  }
}
@keyframes mm-photoflash {
  from {
    filter: brightness(2);
  }
}
@container (max-width:610px) {
  .mm-rack {
    gap: 8px;
  }
  .mm-name {
    font-size: 14px;
  }
  .mm-label div {
    display: grid;
  }
  .mm-footer .mm-submit {
    padding-inline: 12px;
  }
  .mm-status {
    gap: 3px 6px;
  }
  .mm-level-0 .mm-rack,
  .mm-level-5 .mm-rack,
  .mm-level-6 .mm-rack {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
@container (max-width:440px) {
  .mm-label {
    gap: 5px;
  }
  .mm-label svg {
    width: 24px;
    height: 24px;
  }
  .mm-label strong {
    font-size: 15px;
  }
  .mm-label span,
  .mm-status {
    font-size: 12px;
  }
  .mm-rack:not(.mm-three) {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .mm-image {
    height: 79px;
  }
  .mm-mark {
    width: 20px;
    height: 20px;
    font-size: 10px;
    top: 3px;
    left: 3px;
  }
  .mm-name {
    min-height: 34px;
    font-size: 13px;
    padding: 6px 2px;
  }
  .mm-footer {
    gap: 4px;
  }
  .mm-footer .mm-clear {
    padding: 6px 5px;
  }
  .mm-footer .mm-submit {
    padding: 6px 8px;
    font-size: 13px;
  }
  .mm-status {
    display: grid;
    gap: 0;
  }
  .mm-tools .mm-tool {
    padding: 5px 8px;
  }
  .mm-track {
    gap: 10px;
  }
  .mm-station {
    font-size: 12px;
    gap: 3px;
  }
  .mm-station b {
    font-size: 11px;
    width: 17px;
    height: 17px;
  }
  .mm-station:not(:last-child)::after {
    font-size: 11px;
    width: 12px;
  }
  .mm-level-7 .mm-base {
    width: 57px;
    height: 57px;
  }
  .mm-level-7 .mm-image .mm-relic {
    width: 63px;
    height: 43px;
  }
}
@container (max-width:320px) {
  .mm-label svg,
  .mm-footer svg {
    display: none;
  }
  .mm-track {
    gap: 7px;
  }
  .mm-station:not(:last-child)::after {
    width: 9px;
    font-size: 9px;
  }
  .mm-station {
    flex-direction: column;
    padding: 4px 1px;
    gap: 2px;
  }
  .mm-station b {
    width: 15px;
    height: 15px;
    font-size: 10px;
  }
  .mm-name {
    font-size: 12px;
  }
  .mm-status b {
    font-size: 14px;
  }
}
</style>
