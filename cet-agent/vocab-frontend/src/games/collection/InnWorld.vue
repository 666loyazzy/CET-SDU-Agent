<script setup lang="ts">
import { computed, ref } from 'vue'
import type { StageProps, StageEvents } from './stageKit'
import InnScene from './innParts/InnScene.vue'
import InnToken from './innParts/InnToken.vue'

const props = defineProps<StageProps>()
const emit = defineEmits<StageEvents>()
const desks = [
  { name: '客房钥匙架', target: '艾拉的房卡', verb: '交付钥匙', done: '已入住' },
  { name: '客房服务台', target: '升降篮', verb: '送上楼', done: '已送达' },
  { name: '香气橱柜', target: '上餐顺序', verb: '送进零号房', done: '已上餐' },
  { name: '检票印台', target: '旅客簿', verb: '盖章登记', done: '已登记' },
  { name: '屋顶信号台', target: '放飞顺序', verb: '执行放飞', done: '已启程' }
]
const desk = computed(() => desks[props.index])
const needed = computed(() => props.data.answer.length)
const full = computed(() => props.selected.length === needed.value)
const dragging = ref<number | null>(null)
const over = ref(false)
function locked(id: number) {
  return props.passed || (props.stage.kind !== 'pick' && full.value && !props.selected.includes(id))
}
function beginDrag(event: DragEvent, id: number) {
  if (!event.dataTransfer || locked(id) || props.selected.includes(id)) {
    event.preventDefault()
    return
  }
  dragging.value = id
  event.dataTransfer.effectAllowed = 'move'
  event.dataTransfer.setData('text/plain', props.data.options[id])
}
function endDrag() {
  dragging.value = null
  over.value = false
}
function dropItem() {
  const id = dragging.value
  endDrag()
  if (id !== null && !locked(id) && !props.selected.includes(id)) emit('choose', id)
}
</script>

<template>
  <InnScene
    v-if="mode === 'scene'"
    :index="index"
    :passed="passed"
    :ending="ending"
    :selected="selected"
  />
  <section v-else class="cloudinn-desk" :data-station="index" :aria-label="desk.name">
    <header class="cloudinn-top">
      <strong>{{ desk.name }}</strong>
      <span>
        {{ passed ? '✓' : stage.kind === 'order' ? '依次选' : '已选' }} {{ selected.length }} /
        {{ needed }}
      </span>
      <button
        class="cloudinn-reset"
        type="button"
        :disabled="!selected.length || passed"
        @click="emit('clear')"
      >
        ↺ 重置
      </button>
    </header>
    <div class="cloudinn-shelf">
      <button
        v-for="id in order"
        :key="'prop-' + id"
        class="cloudinn-object"
        type="button"
        :data-option-id="id"
        :aria-label="data.options[id]"
        :aria-pressed="selected.includes(id)"
        :disabled="locked(id)"
        :draggable="!locked(id) && !selected.includes(id)"
        @click="emit('choose', id)"
        @dragstart="beginDrag($event, id)"
        @dragend="endDrag"
      >
        <span class="cloudinn-prop">
          <InnToken :item="id" :stage="index" :active="selected.includes(id)" />
          <b v-if="selected.includes(id)" class="cloudinn-mark">{{
            stage.kind === 'order' ? selected.indexOf(id) + 1 : '✓'
          }}</b>
        </span>
        <span class="cloudinn-caption">{{ data.options[id] }}</span>
      </button>
    </div>
    <div class="cloudinn-lower">
      <div
        :key="'tray-' + errors"
        class="cloudinn-target"
        :class="{
          'cloudinn-grab': dragging !== null,
          'cloudinn-over': over,
          'cloudinn-nudge': errors && !passed
        }"
        role="group"
        :aria-label="desk.target"
        aria-live="polite"
        @dragover.prevent="over = dragging !== null"
        @dragleave.self="over = false"
        @drop.prevent="dropItem"
      >
        <div class="cloudinn-tag">
          <b>{{ desk.target }}</b>
          <span v-if="index === 3">① 画师艾拉</span>
          <span v-else-if="dragging !== null">放到这里</span>
          <span v-else-if="!passed">{{ selected.length ? '再点可撤回' : '点选或拖入' }}</span>
        </div>
        <div class="cloudinn-slots">
          <div v-for="n in needed" :key="'slot-' + n" class="cloudinn-slot">
            <span v-if="stage.kind === 'order' || index === 3" class="cloudinn-number">{{
              index === 3 ? '②' : n
            }}</span>
            <button
              v-if="n <= selected.length"
              :key="'token-' + selected[n - 1]"
              type="button"
              class="cloudinn-plug"
              :disabled="passed"
              :aria-label="(passed ? '' : '撤回') + data.options[selected[n - 1]]"
              @click="emit('choose', selected[n - 1])"
            >
              <InnToken :stage="index" :item="selected[n - 1]" :active="true" />
              <span>{{ data.options[selected[n - 1]] }}</span>
            </button>
            <span v-else class="cloudinn-empty" aria-hidden="true">{{
              index === 3 ? '待盖章' : '＋'
            }}</span>
          </div>
        </div>
      </div>
      <button
        type="button"
        class="cloudinn-send"
        data-submit
        :disabled="!full || passed"
        @click="emit('submit')"
      >
        {{ passed ? '✓ ' + desk.done : desk.verb }}
        <svg v-if="!passed" viewBox="0 0 24 21" aria-hidden="true">
          <path d="m1 8 22-7-6 19-6-6-4 5-1-8Z" fill="currentColor" />
          <path d="M6 11 21 3 10 14 7 18Z" fill="#482e3e" opacity=".54" />
        </svg>
      </button>
    </div>
  </section>
</template>

<style scoped>
.cloudinn-desk {
  --shade: light-dark(#532f39, #32243b);
  --ink: light-dark(#5a342d, #ffebd1);
  --tray: light-dark(#fff4d7, #443447);
  --edge: light-dark(#cc9858, #b08267);
  --rack: linear-gradient(#46293d 0%, #854238 78%, #e7a562 79%, #b9714b 82%, #68373a 83%);
  container-type: inline-size;
  background: var(--tray);
  color: var(--ink);
  border: 1px solid var(--edge);
  border-radius: 15px;
  overflow: hidden;
  font-size: 14px;
  line-height: 1.4;
  isolation: isolate;
}
.cloudinn-desk *,
.cloudinn-desk *::before,
.cloudinn-desk *::after {
  box-sizing: border-box;
}
.cloudinn-desk button {
  appearance: none;
  cursor: pointer;
  font: inherit;
  color: inherit;
  background: none;
  border: 0;
  padding: 0;
  margin: 0;
  touch-action: manipulation;
  user-select: none;
}
.cloudinn-desk button:disabled {
  cursor: default;
}
.cloudinn-desk button:focus-visible {
  outline: 3px solid #119eaf;
  outline-offset: 2px;
  z-index: 1;
}
.cloudinn-top {
  display: flex;
  gap: 12px;
  align-items: center;
  padding: 2px 12px;
  color: #fff0d6;
  background: var(--shade);
  border-bottom: 2px solid #d69b58;
}
.cloudinn-top strong {
  margin-right: auto;
  letter-spacing: 0.07em;
  font-weight: 650;
}
.cloudinn-top strong::before {
  content: '✦';
  color: #ffcf69;
  margin-right: 5px;
}
.cloudinn-top span {
  font-variant-numeric: tabular-nums;
  color: #ffdd9f;
}
.cloudinn-desk .cloudinn-reset {
  min-height: 36px;
  font-size: 13px;
  min-width: 46px;
}
.cloudinn-reset:disabled {
  opacity: 0.6;
}
.cloudinn-shelf {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: clamp(4px, 1.8cqi, 16px);
  padding: 8px clamp(5px, 2.5cqi, 28px) 10px;
  background: repeating-linear-gradient(92deg, #ffe2aa0a 0 2px, transparent 3px 15px), var(--rack);
  box-shadow: inset 0 5px 15px #281b373d;
}
.cloudinn-desk[data-station='0'] {
  --rack: linear-gradient(#844331 8%, #f2be72 9%, #83432d 13%, #844632 16%, #623339);
}
.cloudinn-desk[data-station='2'] {
  --rack: linear-gradient(#1f274a, #55496b 66%, #e7ae6a 67%, #bd7754 70%, #56374b 71%);
}
.cloudinn-desk[data-station='3'] {
  --rack: linear-gradient(#195353, #337b6e 68%, #d49956 69%, #85433b 73%, #643239 74%);
}
.cloudinn-desk[data-station='4'] {
  --rack: radial-gradient(ellipse at bottom, #477983, #283756 90%);
}
.cloudinn-desk .cloudinn-object {
  display: flex;
  align-items: center;
  flex-direction: column;
  align-self: stretch;
  border: 1px solid transparent;
  border-radius: 10px;
  position: relative;
  transition:
    background 0.18s ease,
    border-color 0.18s ease;
}
.cloudinn-object[draggable='true'] {
  cursor: grab;
}
.cloudinn-object[draggable='true']:active {
  cursor: grabbing;
}
.cloudinn-object[aria-pressed='true'] {
  border-color: #ffdd8d;
  background: #ffd8862b;
  box-shadow: inset 0 0 13px #ffbb4938;
}
.cloudinn-object:disabled[aria-pressed='false'] .cloudinn-prop {
  filter: saturate(0.55);
  opacity: 0.68;
}
.cloudinn-prop {
  display: grid;
  place-items: center;
  position: relative;
  overflow-x: clip;
  width: min(100%, 112px);
  padding: 4px;
  height: clamp(58px, 15cqi, 94px);
}
.cloudinn-prop svg {
  width: 100%;
  height: 100%;
  min-height: 0;
  min-width: 0;
  filter: drop-shadow(1px 4px 2px #31193270);
  transition: transform 0.24s ease;
}
.cloudinn-object[aria-pressed='true'] svg {
  transform: translateY(-3px) rotate(-6deg);
}
[data-station='0'] .cloudinn-prop::before {
  content: '';
  position: absolute;
  width: 10px;
  height: 10px;
  border-radius: 50%;
  background: #f7ca78;
  left: 55%;
  top: 3px;
  box-shadow: 1px 2px 1px #412a35;
}
[data-station='0'] .cloudinn-prop svg {
  transform-origin: 55% 20%;
}
[data-station='0'] .cloudinn-object[aria-pressed='true'] svg {
  transform: rotate(14deg) translateY(-3px);
}
[data-station='2'] .cloudinn-object[aria-pressed='true'] svg {
  transform: translateY(-3px);
}
[data-station='3'] .cloudinn-object[aria-pressed='true'] svg {
  transform: translateY(3px) rotate(8deg);
}
[data-station='4'] .cloudinn-object[aria-pressed='true'] svg {
  transform: translateY(-4px) rotate(12deg);
}
@media (hover: hover) {
  .cloudinn-object:enabled:hover {
    background: #ffdf9821;
    border-color: #f8c986a6;
  }
  .cloudinn-object:enabled:hover svg {
    transform: translateY(-3px) rotate(-9deg);
  }
  .cloudinn-plug:enabled:hover {
    background: #e4b16229;
  }
  .cloudinn-reset:enabled:hover {
    color: #ffdd88;
  }
}
.cloudinn-mark {
  position: absolute;
  right: 2px;
  top: 1px;
  width: 22px;
  height: 22px;
  line-height: 20px;
  background: #0b6d64;
  border: 1px solid #ffdd87;
  color: white;
  border-radius: 50%;
  box-shadow: 0 2px 6px #34213870;
  font-size: 13px;
}
.cloudinn-caption {
  display: grid;
  place-items: center;
  flex: 1;
  width: min(100%, 115px);
  min-height: 28px;
  background: #ffe3ac;
  color: #522e2c;
  box-shadow: 0 2px 0 #884334;
  border-radius: 7px;
  border: 1px solid #9f623a;
  font-size: clamp(12px, 3.5cqi, 15px);
  font-weight: 650;
  line-height: 1.2;
  padding: 2px 1px;
}
.cloudinn-object[aria-pressed='true'] .cloudinn-caption {
  background: #0e645b;
  color: #fff8dd;
  border-color: #ffde93;
}
.cloudinn-lower {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  align-items: center;
  gap: 12px;
  padding: 12px;
}
.cloudinn-target {
  display: flex;
  align-items: center;
  gap: 10px;
  min-width: 0;
  padding: 5px 9px;
  border: 1px dashed var(--edge);
  border-radius: 10px;
  background: light-dark(#ffe9be, #312839);
}
.cloudinn-target.cloudinn-grab {
  outline: 2px dashed #28b8ad;
  outline-offset: 1px;
}
.cloudinn-target.cloudinn-over {
  outline-style: solid;
  box-shadow: inset 0 0 14px #28b8ad73;
}
.cloudinn-target.cloudinn-grab * {
  pointer-events: none;
}
.cloudinn-tag {
  display: grid;
  text-align: center;
  flex: none;
  font-size: 14px;
  gap: 2px;
}
.cloudinn-tag span {
  font-size: 12px;
  opacity: 0.9;
}
.cloudinn-slots {
  display: flex;
  flex: 1;
  gap: 5px;
  min-width: 0;
}
.cloudinn-slot {
  display: flex;
  align-items: center;
  justify-content: center;
  position: relative;
  min-width: 0;
  flex: 1;
  min-height: 50px;
  background: var(--tray);
  border: 1px solid var(--edge);
  border-radius: 8px;
}
[data-station='0'] .cloudinn-slot {
  border-radius: 7px 22px 22px 7px;
}
[data-station='1'] .cloudinn-slot {
  border-radius: 4px 4px 15px 15px;
  border-bottom: 3px double var(--edge);
}
[data-station='3'] .cloudinn-slot {
  border: 0;
  border-bottom: 2px dotted var(--edge);
  border-radius: 0;
}
[data-station='4'] .cloudinn-slot {
  border-radius: 14px;
}
.cloudinn-number {
  position: absolute;
  top: 2px;
  left: 6px;
  font-size: 12px;
  font-weight: 700;
}
.cloudinn-empty {
  opacity: 0.75;
}
.cloudinn-desk .cloudinn-plug {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 2px;
  width: 100%;
  min-height: 48px;
  padding: 2px;
  border-radius: inherit;
  font-size: clamp(12px, 2cqi, 14px);
  font-weight: 600;
  animation: cloudinn-land 0.24s ease-out;
}
.cloudinn-plug svg {
  width: 42px;
  height: 35px;
  flex: none;
}
.cloudinn-desk .cloudinn-send {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 7px;
  min-height: 45px;
  padding: 9px 15px;
  background: #10645e;
  color: #fff8dc;
  border-radius: 10px;
  box-shadow: 0 3px 0 #154341;
  font-weight: 700;
}
.cloudinn-send svg {
  width: 21px;
  height: 20px;
}
.cloudinn-desk .cloudinn-send:enabled:hover {
  background: #08786c;
}
.cloudinn-desk .cloudinn-send:enabled:active {
  transform: translateY(2px);
  box-shadow: 0 1px 0 #154341;
}
.cloudinn-desk .cloudinn-send:disabled {
  background: light-dark(#d6c0a4, #614d56);
  color: var(--ink);
  box-shadow: none;
}
.cloudinn-nudge {
  animation: cloudinn-retry 0.32s;
}
@container (max-width:670px) {
  .cloudinn-lower {
    grid-template-columns: minmax(0, 1fr);
    gap: 7px;
    padding: 8px;
  }
  .cloudinn-desk .cloudinn-send {
    min-height: 40px;
    padding: 6px 10px;
  }
}
@container (max-width:494px) {
  .cloudinn-target {
    padding: 5px;
    gap: 6px;
  }
  .cloudinn-desk .cloudinn-plug {
    flex-direction: column;
    font-size: 12px;
    gap: 0;
    line-height: 1.2;
  }
  .cloudinn-plug svg {
    width: 34px;
    height: 29px;
  }
  .cloudinn-tag {
    font-size: 12px;
  }
  .cloudinn-tag span {
    font-size: 11px;
  }
  .cloudinn-number {
    top: 2px;
    left: 5px;
    font-size: 11px;
  }
  .cloudinn-top {
    padding-inline: 7px;
    font-size: 13px;
    gap: 6px;
  }
  .cloudinn-top strong {
    letter-spacing: 0;
  }
  .cloudinn-mark {
    font-size: 12px;
    width: 19px;
    height: 19px;
    line-height: 17px;
    right: 0;
  }
  .cloudinn-slot {
    min-height: 53px;
  }
}
@container (max-width:374px) {
  [data-station='2'] .cloudinn-target,
  [data-station='4'] .cloudinn-target {
    display: grid;
    grid-template-columns: minmax(0, 1fr);
  }
  [data-station='2'] .cloudinn-tag,
  [data-station='4'] .cloudinn-tag {
    display: flex;
    justify-content: space-between;
  }
  .cloudinn-prop {
    padding: 5px;
  }
}
@container (max-width:364px) {
  [data-station='4'] .cloudinn-shelf {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  [data-station='4'] .cloudinn-prop {
    height: 49px;
  }
}
@keyframes cloudinn-land {
  0% {
    transform: translateY(-7px) scale(0.86);
    opacity: 0.35;
  }
  75% {
    transform: translateY(2px);
  }
}
@keyframes cloudinn-retry {
  25%,
  75% {
    transform: translateX(-3px);
  }
  50% {
    transform: translateX(3px);
  }
}
@media (prefers-reduced-motion: reduce) {
  .cloudinn-desk .cloudinn-plug,
  .cloudinn-desk .cloudinn-nudge,
  .cloudinn-desk .cloudinn-object,
  .cloudinn-prop svg {
    animation: none;
    transition: none;
  }
}
</style>
