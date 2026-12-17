<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import type { StageProps, StageEvents } from './stageKit'
import CinemaFrame from './cinemaParts/CinemaFrame.vue'
import OpenAir from './cinemaParts/OpenAir.vue'

const props = defineProps<StageProps>()
const emit = defineEmits<StageEvents>()

const tools = [
  { title: '原片柜', action: '开盒验片', instruction: '挑一只片盒，掀盖查看' },
  { title: '剪接机', action: '接合胶片', instruction: '按放映顺序剪入镜头' },
  { title: '对片灯箱', action: '保留特写', instruction: '把两格底片放到灯箱比对' },
  { title: '字幕插片器', action: '嵌入字幕', instruction: '定位切口，插入字幕卡' },
  { title: '影偶架', action: '拉开幕布', instruction: '按登台次序挂好影偶' },
  { title: '现场指挥台', action: '开始重映', instruction: '按出场顺序排好提示键' }
]
const tool = computed(() => tools[props.index])
const needed = computed(() => props.data.answer.length)
const full = computed(() => props.selected.length === needed.value)
const inserting = computed(() => props.index === 3)
const ordered = computed(() => props.stage.kind === 'order')
const finale = computed(() => props.ending || (props.passed && props.index === props.total - 1))
const spliceLabels = ['递线', '接线', '鞠躬', '借一阵风']
const track = computed(() => {
  if (!inserting.value) return props.selected.slice()
  const gestures = [0, 1, 2]
  if (props.selected.length) gestures.splice(props.selected[0], 0, 3)
  return gestures
})
const slots = computed(() => (inserting.value ? track.value.length : needed.value))
function label(id: number) {
  return inserting.value ? spliceLabels[id] : props.data.options[id]
}

// Each instance reads only the user's cuts. The preview never grades a sequence.
const cursor = ref<number | null>(null)
const running = ref(false)
let timer: ReturnType<typeof setTimeout> | undefined
const current = computed(() => {
  if (cursor.value !== null) return track.value[cursor.value] ?? -1
  if (inserting.value) return props.selected.length ? 3 : -1
  return props.selected[props.selected.length - 1] ?? -1
})
function pause() {
  clearTimeout(timer)
  running.value = false
}
function closePreview() {
  pause()
  cursor.value = null
}
function cue(i: number) {
  pause()
  cursor.value = i
}
function advance() {
  timer = setTimeout(() => {
    if (cursor.value === null || cursor.value >= track.value.length - 1) {
      pause()
      return
    }
    cursor.value++
    advance()
  }, 1180)
}
function togglePreview() {
  if (running.value) {
    pause()
    return
  }
  if (!track.value.length) return
  if (cursor.value === null || cursor.value === track.value.length - 1) cursor.value = 0
  running.value = true
  advance()
}
watch(
  () => [props.index, track.value.join(','), props.passed],
  () => {
    closePreview()
    if (
      props.mode === 'scene' &&
      !finale.value &&
      track.value.length > 1 &&
      (props.passed || (inserting.value && props.selected.length)) &&
      !window.matchMedia?.('(prefers-reduced-motion: reduce)').matches
    )
      togglePreview()
  }
)
onBeforeUnmount(pause)

function blocked(id: number) {
  return props.passed || (props.stage.kind !== 'pick' && full.value && !props.selected.includes(id))
}
</script>

<template>
  <OpenAir
    v-if="mode === 'scene'"
    :chapter="index"
    :shot="current"
    :passed="passed"
    :finale="finale"
  />
  <section
    v-else
    :class="['cin-workbench', 'cin-chapter-' + index, { 'cin-printed': passed }]"
    :aria-label="tool.title"
  >
    <header class="cin-header">
      <div class="cin-machine">
        <svg
          viewBox="0 0 32 32"
          width="25"
          height="25"
          fill="none"
          stroke="currentColor"
          stroke-width="1.6"
          aria-hidden="true"
        >
          <circle cx="16" cy="16" r="14" />
          <circle
            v-for="n in 5"
            :key="n"
            cx="16"
            cy="7"
            r="3.2"
            fill="currentColor"
            :transform="'rotate(' + n * 72 + ' 16 16)'"
          />
          <circle cx="16" cy="16" r="2" />
        </svg>
        <span>{{ tool.title }}</span>
        <span class="cin-meter" aria-live="polite">{{ selected.length }} / {{ needed }}</span>
      </div>
      <button
        v-if="index > 0"
        type="button"
        class="cin-preview"
        data-preview
        :disabled="!track.length"
        @click="togglePreview"
      >
        <svg viewBox="0 0 16 16" width="13" height="13" fill="currentColor" aria-hidden="true">
          <path :d="running ? 'M3 2h4v12H3zM9 2h4v12H9z' : 'M3 1 15 8 3 15Z'" />
        </svg>
        {{
          running
            ? '暂停'
            : cursor === null
              ? index > 3
                ? '彩排'
                : '试映'
              : cursor === track.length - 1
                ? '重放'
                : '继续'
        }}
      </button>
      <span v-else class="cin-gauge" aria-hidden="true">35 mm</span>
    </header>
    <div class="cin-tools">
      <div class="cin-bank" role="group" :aria-label="tool.instruction">
        <button
          v-for="(id, position) in order"
          :key="id"
          type="button"
          :data-option-id="id"
          class="cin-piece"
          :aria-pressed="selected.includes(id)"
          :aria-label="
            data.options[id] +
            (ordered && selected.includes(id) ? '，第' + (selected.indexOf(id) + 1) + '位' : '')
          "
          :disabled="blocked(id)"
          @click="emit('choose', id)"
        >
          <span class="cin-art">
            <span v-if="inserting" class="cin-mini-cut" aria-hidden="true">
              <span v-for="node in 4" :key="node" :class="node - 1 === id ? 'cin-intertitle' : ''">
                <CinemaFrame
                  :chapter="3"
                  :shot="node - 1 === id ? 3 : node - 1 - Number(node - 1 > id)"
                />
              </span>
            </span>
            <CinemaFrame v-else :chapter="index" :shot="id" :active="selected.includes(id)" />
          </span>
          <span class="cin-badge" aria-hidden="true">{{
            selected.includes(id)
              ? ordered
                ? selected.indexOf(id) + 1
                : '✓'
              : String.fromCharCode(position + 65)
          }}</span>
          <span class="cin-label">{{ data.options[id] }}</span>
        </button>
      </div>

      <div
        v-if="index !== 0"
        :class="['cin-strip', { 'cin-positions': inserting }]"
        :aria-label="tool.title + '预览'"
      >
        <button
          v-for="slot in slots"
          :key="slot"
          :data-cue="slot - 1"
          type="button"
          :class="[
            'cin-slot',
            {
              'cin-current': cursor === slot - 1,
              'cin-inserted': inserting && track[slot - 1] === 3,
              'cin-empty': slot > track.length
            }
          ]"
          :aria-label="slot > track.length ? '空位' : '定格查看' + label(track[slot - 1])"
          :disabled="slot > track.length"
          @click="cue(slot - 1)"
        >
          <span class="cin-num" aria-hidden="true">{{
            ordered ? '0' + slot : inserting ? '◇' : '＋'
          }}</span>
          <template v-if="slot <= track.length">
            <span class="cin-print">
              <CinemaFrame :chapter="index" :shot="track[slot - 1]" :active="cursor === slot - 1" />
            </span>
            <span class="cin-name">{{ label(track[slot - 1]) }}</span>
          </template>
          <span v-else class="cin-name">{{
            index === 4 ? '空台' : index === 5 ? '待命' : '空位'
          }}</span>
        </button>
      </div>

      <div v-if="cursor !== null" class="cin-viewer" data-viewer>
        <div class="cin-loop" :key="current">
          <CinemaFrame :chapter="index" :shot="current" :active="running" />
        </div>
        <div class="cin-counter" aria-live="polite">
          <span>{{ cursor + 1 }} / {{ track.length }}</span>
          <strong>{{ label(current) }}</strong>
          <button type="button" class="cin-close" @click="closePreview">收起预览</button>
        </div>
      </div>
    </div>
    <div class="cin-foot">
      <span class="cin-instruction">
        {{
          passed
            ? '已收录进正片'
            : selected.length && stage.kind !== 'pick'
              ? '再点已选项可撤下'
              : tool.instruction
        }}
      </span>
      <button
        type="button"
        class="cin-clear"
        data-clear
        :disabled="passed || !selected.length"
        @click="emit('clear')"
      >
        重置
      </button>
      <button
        type="button"
        data-submit
        class="cin-submit"
        :disabled="passed || !full"
        @click="emit('submit')"
      >
        <svg
          v-if="passed"
          width="16"
          height="16"
          viewBox="0 0 20 20"
          fill="none"
          stroke="currentColor"
          stroke-width="2.7"
          aria-hidden="true"
        >
          <path d="m3 10 5 5 9-10" />
        </svg>
        {{ passed ? '已完成' : tool.action }}
      </button>
    </div>
  </section>
</template>

<style scoped>
.cin-workbench {
  --cin-card: light-dark(#fff9ea, #393040);
  --cin-base: light-dark(#f2e6d6, #272334);
  --cin-type: light-dark(#3f2841, #fff1da);
  --cin-dim: light-dark(#684f57, #decbca);
  --cin-rule: light-dark(#cfb79d, #605061);
  --cin-edge: light-dark(#823956, #ffc878);
  --cin-gold: #ffcf82;
  --cin-night: #2b2039;
  --cin-mono: var(--cet-mono, ui-monospace, monospace);
  container: cin-bank / inline-size;
  color: var(--cin-type);
  background: var(--cin-base);
  border: 1px solid var(--cin-rule);
  border-radius: 15px;
  box-shadow: 0 3px 0 #37233a14;
  font: 14px/1.45 var(--cet-font, 'PingFang SC', 'Microsoft YaHei', sans-serif);
}
.cin-workbench * {
  box-sizing: border-box;
}
.cin-workbench button {
  cursor: pointer;
  margin: 0;
  padding: 0;
  border: 0;
  min-width: 0;
  color: inherit;
  font: inherit;
  background: none;
  touch-action: manipulation;
  -webkit-tap-highlight-color: transparent;
}
.cin-workbench button:disabled {
  cursor: default;
}
.cin-workbench button:focus-visible {
  outline: 3px solid #36a3c5;
  outline-offset: 2px;
  z-index: 2;
}
.cin-header,
.cin-machine,
.cin-foot,
.cin-preview,
.cin-submit {
  display: flex;
  align-items: center;
  gap: 9px;
}
.cin-header {
  justify-content: space-between;
  background:
    radial-gradient(circle at 15px 50%, #cd9679 2px, #140f22 3px, transparent 4px),
    radial-gradient(circle at calc(100% - 15px) 50%, #cd9679 2px, #140f22 3px, transparent 4px),
    linear-gradient(103deg, var(--cin-night), #583450);
  border-radius: 14px 14px 0 0;
  min-height: 51px;
  padding: 6px 30px;
  color: #fff6dd;
  box-shadow: inset 0 -2px #1810235c;
}
.cin-machine {
  font-size: 15px;
  font-weight: 700;
  white-space: nowrap;
}
.cin-machine svg,
.cin-gauge {
  color: var(--cin-gold);
}
.cin-meter,
.cin-gauge {
  font: 700 12px/1.4 var(--cin-mono);
  letter-spacing: 1px;
}
.cin-meter {
  background: #1b142a;
  color: var(--cin-gold);
  padding: 4px 9px;
  border-radius: 6px;
  box-shadow: 0 1px 0 #b47c77;
}
.cin-workbench .cin-preview {
  white-space: nowrap;
  flex-shrink: 0;
  border: 1px solid #cf9b82;
  border-radius: 30px;
  min-height: 35px;
  gap: 5px;
  padding: 3px 12px;
  font-size: 13px;
  color: #ffdfa9;
}
.cin-preview:disabled {
  opacity: 0.6;
}
.cin-preview:enabled:hover {
  background: #ffffff16;
}
.cin-tools {
  padding: 14px 15px 0;
}
.cin-bank {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 10px;
}
.cin-workbench .cin-piece {
  position: relative;
  display: flex;
  flex-direction: column;
  color: var(--cin-type);
  border: 1px solid var(--cin-rule);
  border-radius: 7px;
  background: var(--cin-card);
  box-shadow: 0 3px 0 var(--cin-rule);
  transition:
    transform 0.2s ease,
    box-shadow 0.2s ease;
}
.cin-piece[aria-pressed='true'] {
  box-shadow: 0 0 0 2px var(--cin-edge);
  border-color: var(--cin-edge);
}
.cin-piece[aria-pressed='true'] .cin-label {
  background: var(--cin-edge);
  color: light-dark(#fff6e5, #382337);
}
.cin-art {
  position: relative;
  width: 100%;
  display: grid;
  place-items: center;
  border-radius: 6px 6px 0 0;
  background: radial-gradient(ellipse at 50% 25%, #fff5d8, #ebbe88);
  height: clamp(76px, 13cqi, 109px);
  overflow: hidden;
}
.cin-badge {
  position: absolute;
  top: 5px;
  left: 5px;
  background: #39253ded;
  color: #ffe7af;
  border-radius: 6px;
  font: 700 12px/1 var(--cin-mono);
  width: 22px;
  height: 22px;
  display: grid;
  place-items: center;
  box-shadow: 0 0 0 1px #fff3cb4d;
}
.cin-piece[aria-pressed='true'] .cin-badge {
  background: #ffc569;
  color: #351c35;
  box-shadow: 0 0 0 1.5px #553448;
}
.cin-label {
  display: grid;
  place-items: center;
  flex-grow: 1;
  width: 100%;
  border-radius: 0 0 5px 5px;
  padding: 7px 2px;
  text-align: center;
  text-wrap: balance;
  font-size: 13px;
  font-weight: 650;
}
.cin-piece:disabled[aria-pressed='false'] {
  opacity: 0.64;
}
.cin-printed .cin-piece:disabled[aria-pressed='false'] {
  filter: grayscale(0.8);
}
.cin-chapter-0 .cin-bank {
  background: repeating-linear-gradient(#46263a 0 4px, #4c2c40 4px 6px);
  border-radius: 9px;
  padding: 11px;
  box-shadow: inset 0 0 0 3px #81515a;
}
.cin-chapter-0 .cin-art {
  background: radial-gradient(ellipse at 50% 60%, #e4bb8b, #a86c5e);
  padding: 3px 0;
}
.cin-chapter-0 .cin-piece {
  color: #3d2641;
  background: #ffe6b6;
  border-color: #cd936f;
  box-shadow: 0 3px #9d5951;
}
.cin-chapter-0 .cin-piece[aria-pressed='true'] {
  box-shadow: 0 0 0 2px var(--cin-gold);
}
.cin-chapter-1 .cin-art,
.cin-chapter-2 .cin-art {
  padding: 7px 6px;
  box-shadow: inset 0 0 0 7px var(--cin-night);
}
.cin-chapter-1 .cin-art::before,
.cin-chapter-2 .cin-art::before {
  content: '';
  position: absolute;
  inset: 2px 7px;
  border-block: 3px dashed #e9c398;
}
.cin-chapter-2 .cin-bank {
  grid-template-columns: repeat(5, minmax(0, 1fr));
}
.cin-chapter-2 .cin-art {
  background: radial-gradient(ellipse, #fffbdd, #dfbd9b);
}
.cin-chapter-2 .cin-label {
  letter-spacing: -0.25px;
}
.cin-mini-cut {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  width: 100%;
  gap: 3px;
}
.cin-chapter-3 .cin-art {
  padding: 5px;
  background: #49334c;
}
.cin-mini-cut > span {
  display: grid;
  place-items: center;
  border-radius: 2px;
  background: #ffdb9e;
  height: clamp(32px, 10cqi, 50px);
}
.cin-mini-cut .cin-intertitle {
  background: #322439;
  border: 2px solid var(--cin-gold);
  box-shadow: 0 0 7px #ffd47c85;
  transform: translateY(-6px);
}
.cin-chapter-3 .cin-badge {
  display: none;
}
.cin-chapter-3 .cin-piece[aria-pressed='true'] .cin-intertitle {
  transform: translateY(0);
}
.cin-chapter-4 .cin-art {
  background:
    linear-gradient(100deg, #741d40 4%, #ab4150 6%, transparent 15%),
    linear-gradient(260deg, #741d40 4%, #ab4150 6%, transparent 15%),
    radial-gradient(#fff6c0, #e5985c);
  border-bottom: 5px solid #6d3947;
  padding: 3px 5px 0;
}
.cin-chapter-4 .cin-art svg {
  filter: drop-shadow(4px 2px 1px #65384757);
}
.cin-chapter-5 .cin-art {
  border: 5px solid #483148;
  background: radial-gradient(ellipse at center, #e2c396, #aa795e);
}
.cin-chapter-5 .cin-piece {
  border-bottom: 4px solid #b4907b;
  box-shadow: 0 4px #5b3c4e;
}
.cin-chapter-5 .cin-piece[aria-pressed='true'] .cin-art {
  background: radial-gradient(#fff9cc, #ffc06c);
  border-color: #9d5056;
}
.cin-strip {
  position: relative;
  display: flex;
  margin-top: 14px;
  background: var(--cin-night);
  border-radius: 6px;
  padding: 10px 7px;
  gap: 6px;
}
.cin-strip::before {
  content: '';
  pointer-events: none;
  position: absolute;
  inset: 3px 7px;
  background:
    repeating-linear-gradient(90deg, #e9bd90 0 6px, transparent 6px 13px) top / 100% 3px no-repeat,
    repeating-linear-gradient(90deg, #e9bd90 0 6px, transparent 6px 13px) bottom / 100% 3px
      no-repeat;
  opacity: 0.8;
}
.cin-workbench .cin-slot {
  flex: 1;
  position: relative;
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 4px;
  align-items: center;
  min-height: 46px;
  background: #f7d8a4;
  border: 1px solid transparent;
  color: #381f39;
  border-radius: 4px;
  font-size: 12px;
  padding: 3px;
}
.cin-workbench .cin-empty {
  background: #392d48;
  color: #efccac;
  border: 1px dashed #986c72;
}
.cin-slot.cin-current {
  box-shadow: 0 0 0 2px #ff9b4a;
  background: #fff5cb;
}
.cin-slot.cin-inserted {
  background: #6d365b;
  color: #ffedc8;
}
.cin-num {
  font: 700 11px/1 var(--cin-mono);
}
.cin-name {
  line-height: 1.4;
  font-weight: 600;
}
.cin-print {
  width: clamp(42px, 8cqi, 65px);
  height: 35px;
}
.cin-viewer {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: clamp(10px, 3.2cqi, 30px);
  background: #241b31;
  color: #ffefc8;
  padding: 9px;
  border-radius: 6px;
  margin-top: 8px;
}
.cin-loop {
  width: min(60%, 225px);
  aspect-ratio: 1.875;
  background: radial-gradient(ellipse, #fff5d2, #efc78d);
  box-shadow: 0 0 14px #ffae6133;
  animation: cin-flip 0.25s ease;
}
.cin-counter {
  display: grid;
  justify-items: start;
  gap: 4px;
  font-size: 13px;
}
.cin-counter > span {
  color: var(--cin-gold);
  font: 600 12px var(--cin-mono);
}
.cin-workbench .cin-close {
  color: #ffe0b6;
  text-decoration: underline;
  min-height: 33px;
  font-size: 13px;
}
.cin-foot {
  padding: 13px 15px;
  gap: 12px;
}
.cin-instruction {
  margin-right: auto;
  font-size: 12px;
  color: var(--cin-dim);
}
.cin-workbench .cin-clear {
  min-height: 40px;
  padding: 0 5px;
  color: var(--cin-type);
  flex-shrink: 0;
}
.cin-workbench .cin-submit {
  flex-shrink: 0;
  background: #743352;
  box-shadow: 0 3px #4a1b3c;
  border: 1px solid #9f5170;
  min-height: 39px;
  padding: 6px 18px;
  justify-content: center;
  border-radius: 9px;
  color: #fff0cc;
  font-weight: 700;
}
.cin-workbench .cin-submit:disabled {
  color: var(--cin-dim);
  background: transparent;
  box-shadow: none;
  border: 1px solid var(--cin-rule);
}
.cin-workbench .cin-clear:disabled {
  opacity: 0.55;
}
.cin-printed .cin-submit:disabled {
  background: light-dark(#e1ecdb, #274538);
  color: light-dark(#2e5944, #cef3bd);
}
@media (hover: hover) {
  .cin-piece:enabled[aria-pressed='false']:hover {
    transform: translateY(-2px);
  }
  .cin-submit:enabled:hover {
    background: #924467;
  }
  .cin-clear:enabled:hover {
    text-decoration: underline;
  }
  .cin-slot:enabled:hover {
    outline: 1px solid #ffcd6f;
  }
}
@container cin-bank (max-width: 685px) {
  .cin-chapter-2 .cin-bank {
    grid-template-columns: repeat(6, minmax(0, 1fr));
  }
  .cin-chapter-2 .cin-piece {
    grid-column: span 2;
  }
  .cin-chapter-2 .cin-piece:nth-child(4) {
    grid-column: 2 / span 2;
  }
  .cin-slot .cin-num {
    display: none;
  }
  .cin-slot.cin-empty .cin-num {
    display: inline;
  }
  .cin-badge {
    width: 19px;
    height: 19px;
    font-size: 11px;
  }
}
@container cin-bank (max-width: 528px) {
  .cin-bank {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 9px;
  }
  .cin-tools {
    padding: 10px 10px 0;
  }
  .cin-foot {
    gap: 8px;
    padding: 10px;
  }
  .cin-chapter-0 .cin-bank {
    padding: 9px;
  }
  .cin-chapter-2 .cin-bank {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .cin-chapter-2 .cin-piece,
  .cin-chapter-2 .cin-piece:nth-child(4) {
    grid-column: auto;
  }
  .cin-chapter-2 .cin-piece:last-child {
    grid-column: 1 / -1;
    flex-direction: row;
    align-items: stretch;
  }
  .cin-chapter-2 .cin-piece:last-child .cin-art {
    width: 49%;
    border-radius: 6px 0 0 6px;
  }
  .cin-chapter-2 .cin-piece:last-child .cin-label {
    width: 51%;
    border-radius: 0 6px 6px 0;
  }
  .cin-art {
    height: 68px;
  }
  .cin-badge {
    top: 3px;
    left: 3px;
  }
  .cin-label {
    padding-block: 6px;
    font-size: 12px;
  }
  .cin-slot .cin-print {
    width: 50px;
    height: 25px;
  }
  .cin-slot .cin-name {
    width: 100%;
  }
  .cin-slot.cin-empty .cin-name {
    width: auto;
  }
  .cin-header {
    padding-inline: 25px;
  }
  .cin-instruction {
    line-height: 1.45;
  }
  .cin-workbench .cin-submit {
    padding: 6px 13px;
  }
  .cin-counter {
    min-width: 84px;
    max-width: 45%;
  }
}
@container cin-bank (max-width: 358px) {
  .cin-machine {
    gap: 6px;
    font-size: 14px;
  }
  .cin-meter {
    padding: 4px 6px;
  }
  .cin-header {
    background: linear-gradient(103deg, var(--cin-night), #583450);
    padding-inline: 10px;
  }
  .cin-slot .cin-print {
    width: 38px;
  }
  .cin-preview,
  .cin-clear,
  .cin-submit {
    font-size: 13px !important;
  }
  .cin-workbench .cin-preview {
    padding-inline: 9px;
  }
  .cin-workbench .cin-submit {
    padding-inline: 9px;
  }
  .cin-chapter-0 .cin-label,
  .cin-chapter-2 .cin-label {
    font-size: 11.5px;
  }
  .cin-strip {
    gap: 4px;
    padding-inline: 4px;
  }
  .cin-positions .cin-name {
    font-size: 11px;
  }
}
@container cin-bank (max-width: 300px) {
  .cin-machine svg {
    display: none;
  }
}
@keyframes cin-flip {
  from {
    opacity: 0.25;
  }
  to {
    opacity: 1;
  }
}
@media (prefers-reduced-motion: reduce) {
  .cin-workbench * {
    animation: none !important;
    transition: none !important;
  }
}
</style>
