<script setup lang="ts">
import { computed } from 'vue'
import type { StageProps, StageEvents } from './stageKit'
import OrbitScene from './orbitParts/OrbitScene.vue'
import OrbitGlyph from './orbitParts/OrbitGlyph.vue'
import { clockMinutes, stampValues } from './orbitParts/coordinates'

const props = defineProps<StageProps>()
const emit = defineEmits<StageEvents>()

const panels = [
  ['scan', '舷窗追踪镜', '锁定包裹', '已追踪'],
  ['map', '巡游星图', '发送航线', '已发送'],
  ['link', '目击者专线', '接通频道', '已接通'],
  ['clock', '回声站寄存钟', '申请留筐', '已调取'],
  ['trail', '中转履历', '追溯行程', '已复原'],
  ['chips', '双槽读卡器', '读取声音卡', '已读取'],
  ['tape', '留言磁带机', '保留原声', '已录入'],
  ['post', '星邮贴票台', '加盖邮戳', '已付清'],
  ['room', '旅馆灯光台', '点亮窗口', '已送达'],
  ['mix', '礼盒调音台', '播放礼物', '已签收']
] as const
const panel = computed(() => panels[props.index])
const needed = computed(() => props.data.answer.length)
const full = computed(() => props.selected.length === needed.value)
const inOrder = computed(() => props.stage.kind === 'order')
const postage = computed(() => props.selected.reduce((sum, id) => sum + stampValues[id], 0))
const chosen = (id: number) => props.selected.includes(id)
const disabled = (id: number) =>
  props.passed || (props.stage.kind !== 'pick' && full.value && !chosen(id))
const modeText = computed(() =>
  inOrder.value ? '依次选' : props.stage.kind === 'pick' ? '单选' : '多选'
)

// Calculate flight segments from the displayed (shuffled) positions of the stations.
const positions = [
  [13, 62],
  [38, 37],
  [62, 62],
  [87, 37]
]
const smallPositions = [
  [25, 25],
  [75, 25],
  [25, 75],
  [75, 75]
]
function route(layout: number[][]) {
  const coords = props.selected.map((id) => layout[props.order.indexOf(id)])
  return [[0, 52], ...coords].map((p) => p.join(',')).join(' ')
}
const pin = (i: number) => ({
  '--orb-x': positions[i][0] + '%',
  '--orb-y': positions[i][1] + '%',
  '--orb-mx': smallPositions[i][0] + '%',
  '--orb-my': smallPositions[i][1] + '%'
})
const clockMark = computed(() => clockMinutes[props.selected[0]])
</script>

<template>
  <OrbitScene
    v-if="mode === 'scene'"
    :index="ending ? total - 1 : index"
    :selected="ending && index !== total - 1 ? [] : selected"
    :book="book"
    :passed="passed"
    :ending="ending"
  />
  <section
    v-else
    :class="['orb-console', 'orb-' + panel[0], { 'orb-finished': passed }]"
    :aria-label="panel[1]"
  >
    <header class="orb-head">
      <span class="orb-knob" aria-hidden="true"></span>
      <strong>{{ panel[1] }}</strong>
      <span class="orb-count"
        >{{ modeText }} <b>{{ selected.length }} / {{ needed }}</b></span
      >
      <button
        class="orb-reset"
        type="button"
        :disabled="passed || !selected.length"
        @click="emit('clear')"
      >
        <svg
          width="16"
          height="16"
          viewBox="0 0 20 20"
          fill="none"
          stroke="currentColor"
          stroke-width="1.9"
          stroke-linecap="round"
          stroke-linejoin="round"
          aria-hidden="true"
        >
          <path d="M4 4v5h5M4 9a7 7 0 1 1 1 5" /></svg
        >重置
      </button>
    </header>
    <div class="orb-field" role="group" :aria-label="stage.task">
      <template v-if="index === 1">
        <svg
          v-for="(layout, i) in [positions, smallPositions]"
          :key="i"
          :class="['orb-chart', { 'orb-compact': i === 1 }]"
          viewBox="0 0 100 100"
          preserveAspectRatio="none"
          fill="none"
          aria-hidden="true"
        >
          <path
            d="M0 52Q25 2 54 49T102 33M0 76Q66-10 100 6M40 115Q70-10 100 35"
            stroke="#7994d5"
            stroke-opacity=".52"
            stroke-dasharray="2 5"
            vector-effect="non-scaling-stroke"
          />
          <polyline
            :points="route(layout)"
            stroke="#ffae77"
            stroke-width="5"
            vector-effect="non-scaling-stroke"
          />
          <polyline
            :points="route(layout)"
            stroke="#fff5c0"
            stroke-width="2"
            stroke-dasharray="7 6"
            vector-effect="non-scaling-stroke"
            class="orb-active-line"
          />
        </svg>
      </template>
      <div v-if="index === 3" class="orb-timeline" aria-hidden="true">
        <i v-for="m in [15, 20, 25, 30, 35]" :key="m" :class="{ 'orb-here': m === clockMark }">{{
          m
        }}</i>
      </div>
      <button
        v-for="(id, i) in order"
        :key="id"
        class="orb-item"
        type="button"
        :style="index === 1 ? pin(i) : undefined"
        :data-option-id="id"
        :disabled="disabled(id)"
        :aria-pressed="chosen(id)"
        @click="emit('choose', id)"
      >
        <span class="orb-icon">
          <OrbitGlyph :index="index" :item="id" :lit="chosen(id)" />
          <span v-if="chosen(id)" class="orb-tick" aria-hidden="true">{{
            inOrder ? selected.indexOf(id) + 1 : '✓'
          }}</span>
        </span>
        <span class="orb-label">{{ data.options[id] }}</span>
        <span v-if="index === 2 || index === 6 || index === 9" class="orb-level" aria-hidden="true">
          <i
            v-for="n in 16"
            :key="n"
            :style="{
              height: 3 + (((n + id) * (n + 2)) % 14) + 'px',
              animationDelay: -n * 0.13 + 's'
            }"
          ></i>
        </span>
      </button>
    </div>
    <div class="orb-send">
      <div class="orb-screen" aria-live="polite" aria-atomic="true">
        <span v-if="index === 7" class="orb-fare">★ {{ postage }} 星</span>
        <template v-for="n in needed" :key="n">
          <span v-if="n > 1" class="orb-spacer" aria-hidden="true">{{ inOrder ? '›' : '+' }}</span>
          <span class="orb-dock" :class="{ 'orb-filled': selected[n - 1] !== undefined }">
            <span v-if="inOrder" class="orb-step">{{ n }}</span>
            <span>{{ data.options[selected[n - 1]] ?? (needed === 1 ? '等待选择' : '待选') }}</span>
          </span>
        </template>
      </div>
      <button
        type="button"
        class="orb-submit"
        data-submit
        :disabled="!full || passed"
        @click="emit('submit')"
      >
        <svg
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          stroke-width="2"
          stroke-linecap="round"
          stroke-linejoin="round"
          width="18"
          height="18"
          aria-hidden="true"
        >
          <path v-if="passed" d="M4 12l6 6 10-12" />
          <path v-else-if="index === 9" d="M5 3v18l15-9Z" fill="currentColor" />
          <path v-else d="M21 3 3 10l7 4 4 7ZM10 14 21 3" /></svg
        >{{ passed ? panel[3] : panel[2] }}
      </button>
    </div>
  </section>
</template>
<style scoped>
.orb-console {
  --orb-glow: #8af0df;
  --orb-warm: #ffcd87;
  --orb-line: #53688e;
  --orb-base: #171c3d;
  container: orbitPanel / inline-size;
  color: #fff7ea;
  background: linear-gradient(
    145deg,
    light-dark(#354573, #272f55) 0%,
    light-dark(#2a3159, #171c39) 60%,
    light-dark(#34396a, #25294e)
  );
  border: 1px solid light-dark(#6573a0, #59618a);
  border-radius: 17px;
  overflow: hidden;
  box-shadow:
    inset 0 2px #a4b1e352,
    inset 0 -3px #15183588,
    0 5px 15px #0c183415;
  font-size: 14px;
  line-height: 1.4;
}
.orb-console * {
  box-sizing: border-box;
}
.orb-console button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font: inherit;
  color: inherit;
  letter-spacing: normal;
  margin: 0;
  border: 0;
  padding: 0;
  background: none;
  cursor: pointer;
  touch-action: manipulation;
  -webkit-tap-highlight-color: transparent;
  transition:
    background-color 0.2s,
    box-shadow 0.2s,
    opacity 0.2s;
}
.orb-console button:disabled {
  cursor: default;
}
.orb-console button:focus-visible {
  outline: 3px solid #fff5b5;
  outline-offset: 2px;
  z-index: 2;
}
.orb-head,
.orb-send,
.orb-count,
.orb-screen,
.orb-dock {
  display: flex;
  align-items: center;
}
.orb-head {
  gap: 10px;
  padding: 5px 14px;
}
.orb-head strong {
  font-size: 15px;
  letter-spacing: 0.05em;
}
.orb-knob {
  width: 12px;
  height: 12px;
  border: 2px solid #151e40;
  border-radius: 50%;
  background: var(--orb-glow);
  box-shadow: 0 0 9px #5fffe477;
}
.orb-count {
  margin-left: auto;
  color: #d4ddfc;
  font-size: 13px;
  gap: 7px;
}
.orb-count b {
  font-variant-numeric: tabular-nums;
  color: var(--orb-warm);
  white-space: nowrap;
}
.orb-console .orb-reset {
  gap: 4px;
  min-height: 34px;
  padding: 0 5px;
  border-radius: 8px;
  color: #c5d8f9;
  font-size: 13px;
}
.orb-reset:disabled {
  opacity: 0.58;
}
.orb-reset:enabled:hover {
  background-color: #131938;
  color: white;
}
.orb-field {
  position: relative;
  isolation: isolate;
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: clamp(6px, 1.35cqi, 14px);
  padding: 14px;
  margin: 0 9px;
  border: 1px solid #505e88;
  border-radius: 12px;
  background:
    linear-gradient(#6f8fdf0b 1px, transparent 1px),
    linear-gradient(90deg, #6f8fdf0b 1px, transparent 1px),
    radial-gradient(ellipse at 47% 80%, #33457490, transparent 74%), var(--orb-base);
  background-size:
    25px 25px,
    25px 25px,
    100% 100%,
    100% 100%;
  box-shadow: inset 0 2px 8px #0b0e27ac;
}
.orb-field .orb-item {
  flex-direction: column;
  min-width: 0;
  min-height: 55px;
  padding: 7px 3px;
  border: 1px solid #4c608d;
  border-radius: 12px;
  background: #2a355d;
  box-shadow:
    inset 0 1px #ffffff15,
    0 3px #0c1331;
  gap: 3px;
  font-size: 14px;
  font-weight: 650;
}
.orb-icon {
  display: block;
  position: relative;
  flex: none;
  transition: transform 0.25s ease;
}
.orb-icon svg {
  display: block;
  width: clamp(60px, 11.75cqi, 90px);
  height: auto;
}
.orb-tick {
  position: absolute;
  top: 0;
  right: -5px;
  display: grid;
  place-items: center;
  width: 22px;
  height: 22px;
  background: var(--orb-glow);
  border: 2px solid #203961;
  border-radius: 50%;
  font-weight: 900;
  color: #102944;
  font-size: 13px;
  line-height: 1;
  animation: orb-confirm 0.29s ease-out;
}
.orb-field .orb-item:enabled:hover .orb-icon {
  transform: translateY(-3px);
}
.orb-field .orb-item:enabled:hover {
  border-color: #afbff3;
}
.orb-field .orb-item:enabled:active .orb-icon {
  transform: scale(0.9);
}
.orb-field .orb-item:disabled[aria-pressed='false'] {
  opacity: 0.62;
}
.orb-label {
  display: block;
  max-width: 100%;
  overflow-wrap: anywhere;
}
.orb-level {
  display: flex;
  gap: 2px;
  align-items: center;
  justify-content: center;
  height: 18px;
  color: #8495be;
}
.orb-level i {
  width: 3px;
  background: currentColor;
  display: block;
  border-radius: 3px;
}
.orb-item[aria-pressed='true'] .orb-level i {
  animation: orb-mix-wave 0.5s ease-in-out infinite alternate;
  color: var(--orb-glow);
}
/* Tracking sight, live route, and incoming calls */
.orb-scan .orb-item,
.orb-map .orb-item {
  border-color: transparent;
  background: none;
  box-shadow: none;
}
.orb-scan .orb-icon,
.orb-clock .orb-icon {
  border-radius: 50%;
  background: radial-gradient(#59659a, #2a3459 68%, transparent 69%);
}
.orb-scan .orb-icon::before,
.orb-scan .orb-icon::after {
  content: '';
  position: absolute;
  inset: 0;
  pointer-events: none;
  border-top: 2px solid #647caf;
  border-left: 2px solid #647caf;
  width: 12px;
  height: 12px;
  border-top-left-radius: 4px;
}
.orb-scan .orb-icon::after {
  transform: rotate(180deg);
  inset: auto 0 0 auto;
}
.orb-scan .orb-item[aria-pressed='true'] .orb-icon::before,
.orb-scan .orb-item[aria-pressed='true'] .orb-icon::after {
  border-color: var(--orb-glow);
}
.orb-scan .orb-item[aria-pressed='true'] .orb-icon {
  animation: orb-lock 0.45s ease-out;
}
.orb-map .orb-field {
  display: block;
  height: 174px;
  background:
    radial-gradient(circle, #e7faff9e 0.75px, transparent 1.3px) 5px 11px/61px 49px,
    radial-gradient(circle, #b2a2ed8b 0.75px, transparent 1.25px) 13px 9px/44px 31px,
    radial-gradient(ellipse at 75% 40%, #283e70 0%, #15152e 80%);
}
.orb-map .orb-item {
  position: absolute;
  left: var(--orb-x);
  top: var(--orb-y);
  transform: translate(-50%, -50%);
  min-width: 20%;
  padding: 5px;
}
.orb-map .orb-label {
  border-radius: 16px;
  padding: 2px 10px;
  background: #151836;
}
.orb-chart {
  position: absolute;
  inset: 0;
  width: 100%;
  height: 100%;
  pointer-events: none;
}
.orb-compact {
  display: none;
}
.orb-active-line {
  animation: orb-flight-path 3s linear infinite;
}
.orb-link .orb-item {
  background: linear-gradient(125deg, #1c2447 35%, #394778);
  border-radius: 20px 20px 8px 8px;
}
.orb-link .orb-icon {
  border-radius: 50%;
  background: #485b91;
  box-shadow: 0 0 0 1px #8398c4;
}
.orb-link .orb-item[aria-pressed='true'] .orb-icon {
  box-shadow: 0 0 0 2px var(--orb-glow);
}
/* Local time rail, handover belt and collectible cards */
.orb-clock .orb-item {
  border-radius: 45px 45px 12px 12px;
  max-width: 144px;
  width: 100%;
  justify-self: center;
}
.orb-timeline {
  grid-column: 1/-1;
  display: flex;
  justify-content: space-between;
  background: repeating-linear-gradient(90deg, #98abd1 0 1px, transparent 1px 2%) center bottom/95%
    5px no-repeat;
  padding-bottom: 5px;
}
.orb-timeline i {
  font:
    600 12px/19px ui-monospace,
    monospace;
  color: #bccdec;
  padding: 0 6px;
  border-radius: 4px;
}
.orb-timeline .orb-here {
  color: #171c3d;
  background: var(--orb-warm);
}
.orb-trail .orb-field {
  padding-bottom: 20px;
}
.orb-trail .orb-field::after {
  content: '';
  position: absolute;
  inset: auto 11px 6px;
  height: 6px;
  border-radius: 4px;
  background: repeating-linear-gradient(-50deg, #fbc575 0 8px, #44355e 8px 16px);
}
.orb-trail .orb-item {
  background: #303760;
  border-radius: 12px 12px 3px 3px;
  border-bottom: 3px solid #cb9269;
}
.orb-chips .orb-item {
  width: 100%;
  max-width: 125px;
  justify-self: center;
  border-radius: 7px;
  background: linear-gradient(135deg, #727cbb55, transparent 45%), #272b55;
  border-bottom: 4px solid #8299c4;
}
.orb-chips .orb-icon svg {
  width: clamp(65px, 13cqi, 108px);
}
.orb-chips .orb-item[aria-pressed='true'] .orb-icon {
  transform: translateY(-6px) rotate(5deg);
}
.orb-tape .orb-field,
.orb-mix .orb-field {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}
.orb-tape .orb-item,
.orb-mix .orb-item {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr);
  padding: 8px 10px;
  border-radius: 7px;
  background: linear-gradient(150deg, #41497a, #272a53);
}
.orb-tape .orb-icon,
.orb-mix .orb-icon {
  grid-row: 1/3;
}
.orb-tape .orb-label,
.orb-mix .orb-label {
  align-self: end;
  justify-self: center;
}
.orb-tape .orb-level,
.orb-mix .orb-level {
  align-self: start;
  gap: 3px;
}
.orb-mix .orb-item[aria-pressed='true'] .orb-glyph {
  animation: orb-spin-disc 6s linear infinite;
}
.orb-post .orb-field {
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 5px;
}
.orb-post .orb-item {
  box-shadow: none;
  background: #282854;
  border: 1px dashed #9287bb;
}
.orb-post .orb-icon svg {
  width: clamp(62px, 14cqi, 115px);
}
.orb-room .orb-field {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}
.orb-room .orb-item {
  flex-direction: row;
  border: 2px solid #816e91;
  gap: 12px;
  background: linear-gradient(115deg, #202a51, #494074);
}
.orb-room .orb-icon svg {
  width: clamp(54px, 10cqi, 73px);
}
.orb-field .orb-item[aria-pressed='true'] {
  color: #fff9db;
  background: #254864;
  border-color: var(--orb-glow);
  box-shadow:
    inset 0 0 0 1px var(--orb-glow),
    0 0 12px #80ebff33;
}
.orb-room .orb-item[aria-pressed='true'] {
  border-color: var(--orb-warm);
  background: #60485e;
  box-shadow:
    inset 0 0 0 1px var(--orb-warm),
    0 0 16px #ffc07142;
}
/* Live instructions and the outgoing dispatch key */
.orb-send {
  gap: 12px;
  padding: 10px 12px 13px;
}
.orb-screen {
  flex: 1;
  gap: 5px;
  min-height: 44px;
  justify-content: center;
  padding: 6px;
  border: 1px solid #455782;
  border-radius: 9px;
  background: #121832;
  color: #c7d8fa;
  font-size: 13px;
  box-shadow: inset 0 1px 5px #0f1733;
}
.orb-dock {
  gap: 5px;
  flex: 1;
  justify-content: center;
  overflow-wrap: anywhere;
  text-align: center;
}
.orb-step {
  display: inline-grid;
  place-items: center;
  flex: none;
  width: 18px;
  height: 18px;
  font:
    700 12px ui-monospace,
    monospace;
  border-radius: 50%;
  background: #475781;
}
.orb-spacer {
  font-weight: 800;
  color: #91a1c7;
  font-size: 16px;
}
.orb-filled {
  color: var(--orb-glow);
  font-weight: 700;
}
.orb-filled .orb-step {
  color: #142648;
  background: var(--orb-glow);
}
.orb-fare {
  white-space: nowrap;
  color: var(--orb-warm);
  margin-right: 5px;
}
.orb-console .orb-submit {
  flex: none;
  padding: 9px 16px;
  min-height: 44px;
  gap: 7px;
  border-radius: 11px;
  background: linear-gradient(#ffe39c, #ffac6d);
  box-shadow:
    inset 0 1px #ffeabe,
    0 3px #a85455;
  color: #38274c;
  font-weight: 800;
}
.orb-submit:enabled:hover {
  filter: brightness(1.09);
}
.orb-submit:enabled:active {
  transform: translateY(2px);
}
.orb-submit:disabled {
  color: #bcc8ea;
  background: #414b72;
  box-shadow: 0 2px #101632;
}
.orb-finished .orb-submit {
  color: #163648;
  background: var(--orb-glow);
  box-shadow: 0 3px #2d928c;
}
@keyframes orb-confirm {
  from {
    transform: scale(0.2) rotate(20deg);
    opacity: 0;
  }
  to {
    transform: scale(1);
  }
}
@keyframes orb-lock {
  0% {
    scale: 1.12;
    filter: brightness(1.4);
  }
  50% {
    scale: 0.85;
  }
  100% {
    scale: 1;
  }
}
@keyframes orb-flight-path {
  to {
    stroke-dashoffset: -78;
  }
}
@keyframes orb-mix-wave {
  to {
    transform: scaleY(0.27);
  }
}
@keyframes orb-spin-disc {
  to {
    transform: rotate(360deg);
  }
}
@container orbitPanel (max-width:560px) {
  .orb-send {
    flex-wrap: wrap;
    gap: 8px;
    padding: 8px 10px 12px;
  }
  .orb-screen,
  .orb-console .orb-submit {
    flex-basis: 100%;
    min-height: 39px;
  }
  .orb-screen {
    font-size: 12px;
    gap: 2px;
  }
  .orb-dock {
    gap: 4px;
  }
  .orb-field {
    padding: 10px 8px;
  }
  .orb-field .orb-item {
    font-size: 13px;
  }
  .orb-icon svg {
    width: clamp(52px, 14cqi, 70px);
  }
  .orb-clock .orb-field {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .orb-clock .orb-item {
    flex-direction: row;
    max-width: 100%;
    border-radius: 28px 12px 12px 28px;
  }
  .orb-post .orb-field {
    grid-template-columns: repeat(6, minmax(0, 1fr));
    gap: 7px;
  }
  .orb-post .orb-item {
    grid-column: span 2;
  }
  .orb-post .orb-item:nth-child(4) {
    grid-column: 2/4;
  }
  .orb-tape .orb-item,
  .orb-mix .orb-item {
    padding: 6px;
    gap: 4px;
  }
  .orb-tape .orb-level,
  .orb-mix .orb-level {
    gap: 1px;
  }
  .orb-room .orb-item {
    gap: 3px;
  }
  .orb-map .orb-item {
    min-width: 22%;
    padding: 5px;
  }
  .orb-map .orb-label {
    padding: 2px 6px;
  }
  .orb-head {
    padding: 4px 9px;
    gap: 6px;
  }
  .orb-count {
    gap: 3px;
  }
  .orb-head strong {
    font-size: 14px;
    letter-spacing: 0;
  }
}
@container orbitPanel (max-width:425px) {
  .orb-field {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .orb-field .orb-item {
    padding: 5px;
  }
  .orb-map .orb-field {
    height: 206px;
  }
  .orb-map .orb-item {
    left: var(--orb-mx);
    top: var(--orb-my);
    min-width: 40%;
  }
  .orb-chart {
    display: none;
  }
  .orb-compact {
    display: block;
  }
  .orb-link .orb-item,
  .orb-scan .orb-item,
  .orb-trail .orb-item,
  .orb-chips .orb-item {
    flex-direction: row;
    gap: 8px;
  }
  .orb-link .orb-level {
    display: none;
  }
  .orb-tape .orb-field {
    grid-template-columns: 1fr;
  }
  .orb-tape .orb-item {
    display: flex;
    flex-direction: row;
    gap: 9px;
    justify-content: flex-start;
    padding: 1px 8px;
  }
  .orb-tape .orb-level {
    margin-left: auto;
    align-self: center;
  }
  .orb-mix .orb-item {
    display: flex;
    gap: 1px;
  }
  .orb-mix .orb-level {
    align-self: center;
  }
  .orb-dock {
    flex-direction: column;
  }
  .orb-tick {
    width: 19px;
    height: 19px;
    font-size: 12px;
    right: -2px;
  }
  .orb-head strong,
  .orb-count,
  .orb-console .orb-reset {
    font-size: 12px;
  }
  .orb-clock .orb-item {
    flex-direction: column;
    border-radius: 20px;
  }
  .orb-post .orb-item {
    padding: 4px 0;
  }
  .orb-chips .orb-icon svg {
    width: 52px;
  }
}
@container orbitPanel (max-width:345px) {
  .orb-head {
    gap: 4px;
  }
  .orb-knob,
  .orb-tape .orb-level {
    display: none;
  }
  .orb-scan .orb-item,
  .orb-room .orb-item,
  .orb-chips .orb-item,
  .orb-trail .orb-item {
    gap: 2px;
    flex-direction: column;
  }
  .orb-field .orb-item {
    font-size: 12px;
  }
  .orb-console .orb-reset {
    padding: 0 2px;
  }
  .orb-dock {
    gap: 1px;
  }
}
@media (prefers-reduced-motion: reduce) {
  .orb-console * {
    animation: none !important;
    transition: none !important;
  }
}
</style>
