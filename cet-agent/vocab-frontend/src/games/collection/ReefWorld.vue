<script setup lang="ts">
import { computed } from 'vue'
import type { StageProps, StageEvents } from './stageKit'
import ReefCanvas from './reefParts/ReefCanvas.vue'
import type { Frame } from './reefParts/photos'

const props = defineProps<StageProps>()
const emit = defineEmits<StageEvents>()

const stations = [
  { label: '背甲特写', action: '对准小弦', scene: '取景框中，海龟从珊瑚丛里游出。' },
  {
    label: '取景航线',
    action: '沿线出发',
    scene: '潜点图上有四处取景点，金色虚线连接你选的路线。'
  },
  {
    label: '镜头盒',
    action: '装好镜头',
    scene: '小弦游过第一个取景点，取景框按最后选中的镜头变焦。'
  },
  { label: '连拍回看', action: '保留此帧', scene: '小弦朝右游过水下的光影边界。' },
  { label: '底片时间轴', action: '冲洗底片', scene: '木栈桥下，海龟在台阶和木桩之间穿行。' },
  { label: '暗房试样', action: '送交审核', scene: '暗房中的照片会随修图工具的选择更新。' },
  {
    label: '码头展墙',
    action: '点亮展墙',
    scene: '暮色中的码头挂着三个相框，从左到右展示选中的照片。'
  }
]
const station = computed(() => stations[props.index])
const frame = computed<Frame>(() => ({
  advanced: props.book === 'cet6',
  index: props.index,
  selected: [...props.selected],
  order: props.order,
  passed: props.passed,
  ending: props.ending
}))
const count = computed(() => props.data.answer.length)
const full = computed(() => props.selected.length === count.value)
const slots = computed(() => {
  if (props.index === 6) return ['左', '中', '右']
  if (props.index === 4) return ['起始', '中间', '最终']
  return Array.from({ length: count.value }, (_, i) => String(i + 1))
})
const actionIcon = computed(() => [
  'M6 3V18H21M3 6H18V21',
  props.book === 'cet6'
    ? 'M4 11A8 8 0 1 1 7 18M4 5V11H10'
    : 'M12 3C9 7 5 11 5 15A7 7 0 0 0 19 15C19 11 15 7 12 3ZM9 15Q9 18 12 18',
  props.book === 'cet6'
    ? 'M12 3A9 9 0 1 1 12 21A9 9 0 1 1 12 3M12 3V21M15 6V18M18 8V16'
    : 'M12 7A5 5 0 1 1 12 17A5 5 0 1 1 12 7M12 2V4M12 20V22M2 12H4M20 12H22M5 5L6 6M18 18L19 19M5 19L6 18M18 6L19 5',
  props.book === 'cet6'
    ? 'M3 4H21V16H3ZM6 20H18M6 12L10 8L13 11L15 9L18 12'
    : 'M9 13L18 3Q22 1 21 5L12 16M9 13Q5 12 5 17L3 21Q14 21 12 16Z'
])
const isLocked = (id: number) =>
  props.passed || (props.stage.kind !== 'pick' && full.value && !props.selected.includes(id))
</script>

<template>
  <div
    v-if="mode === 'scene'"
    class="reef-scene"
    :class="{ 'reef-focusable': [0, 2, 3, 4].includes(index) && !passed, 'reef-saved': passed }"
    role="img"
    :aria-label="ending ? '码头上的三幅作品赢得了月牙奖牌。' : station.scene"
  >
    <ReefCanvas :frame="frame" />
  </div>
  <section v-else class="reef-lab" :class="'reef-at-' + index" :aria-label="station.label">
    <div class="reef-case">
      <header class="reef-heading">
        <span class="reef-led" :class="{ 'reef-on': full }"></span>
        <strong>{{ station.label }}</strong>
        <span aria-live="polite"
          >{{ stage.kind === 'order' ? '已排' : '已选' }} {{ selected.length }} / {{ count }}</span
        >
        <button
          type="button"
          class="reef-reset"
          :disabled="passed || selected.length === 0"
          @click="emit('clear')"
        >
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <path d="M4 11A8 8 0 1 1 7 18M4 5V11H10" /></svg
          >重置
        </button>
      </header>
      <div
        v-if="stage.kind !== 'pick'"
        class="reef-track"
        :class="{ 'reef-order': stage.kind === 'order' }"
      >
        <template v-for="(slot, i) in slots" :key="i">
          <svg
            v-if="i && stage.kind === 'order'"
            class="reef-arrow"
            viewBox="0 0 20 20"
            aria-hidden="true"
          >
            <path d="M2 10H18M12 4L18 10L12 16" />
          </svg>
          <button
            type="button"
            class="reef-slot"
            :class="{ 'reef-filled': selected[i] !== undefined }"
            :disabled="passed || selected[i] === undefined"
            :aria-label="
              selected[i] === undefined ? '空位 ' + slot : '移除 ' + data.options[selected[i]]
            "
            @click="emit('choose', selected[i])"
          >
            <b>{{ slot }}</b>
            <span>{{
              data.options[selected[i]] ?? (index === 6 ? '待挂' : index === 2 ? '空镜槽' : '待选')
            }}</span>
            <span v-if="selected[i] !== undefined && !passed" aria-hidden="true" class="reef-remove"
              >×</span
            >
          </button>
        </template>
      </div>
      <div class="reef-table">
        <div v-if="index === 5" class="reef-proof">
          <ReefCanvas :frame="frame" proof />
        </div>
        <div class="reef-grid">
          <button
            v-for="id in order"
            :key="id"
            class="reef-tile"
            type="button"
            :class="{ 'reef-picked': selected.includes(id) }"
            :data-option-id="id"
            :aria-pressed="selected.includes(id)"
            :disabled="isLocked(id)"
            @click="emit('choose', id)"
          >
            <span v-if="index === 5" class="reef-tool">
              <svg viewBox="0 0 24 24" aria-hidden="true"><path :d="actionIcon[id]" /></svg>
            </span>
            <span v-else class="reef-thumb">
              <ReefCanvas :frame="frame" :thumbnail="id" />
            </span>
            <span class="reef-name">{{ data.options[id] }}</span>
            <span v-if="selected.includes(id)" class="reef-badge" aria-hidden="true">
              <template v-if="stage.kind === 'order'">{{ selected.indexOf(id) + 1 }}</template>
              <svg v-else viewBox="0 0 20 20"><path d="M4 10L8 14L16 6" /></svg>
            </span>
          </button>
        </div>
      </div>
    </div>
    <footer class="reef-footer">
      <span>{{
        passed
          ? '已收录'
          : stage.kind === 'pick'
            ? '点选画面可切换'
            : full
              ? '点已选项可移除'
              : stage.kind === 'order'
                ? '依次点选，按序排列'
                : '可撤下已选项'
      }}</span>
      <button
        type="button"
        class="reef-shutter"
        data-submit
        :disabled="passed || !full"
        @click="emit('submit')"
      >
        <svg viewBox="0 0 24 24" aria-hidden="true">
          <circle cx="12" cy="12" r="9" />
          <path d="M14 3L9 12M4 8H16M5 18L11 8M11 21L17 11M20 16H9M19 6L14 16" />
        </svg>
        {{ passed ? '已完成' : station.action }}
      </button>
    </footer>
  </section>
</template>

<style scoped>
.reef-scene {
  position: relative;
  width: 100%;
  height: 100%;
  overflow: hidden;
  background: #104864;
}
.reef-focusable {
  cursor: crosshair;
}
.reef-lab {
  container-type: inline-size;
  --reef-accent: #8af1da;
  --reef-cream: #fff5d6;
  --reef-ink: #13283d;
}
.reef-lab *,
.reef-lab *::after,
.reef-lab *::before {
  box-sizing: border-box;
}
.reef-case {
  overflow: hidden;
  background: linear-gradient(145deg, #20445b, #0b1b32 82%);
  border-radius: 16px;
  color: #eefffb;
  padding: 14px;
  font-size: 14px;
}
.reef-lab button {
  display: flex;
  align-items: center;
  justify-content: center;
  position: relative;
  background: transparent;
  border: 0;
  padding: 0;
  color: inherit;
  font: inherit;
  cursor: pointer;
  line-height: 1.4;
  border-radius: 9px;
}
.reef-lab svg {
  flex-shrink: 0;
  width: 18px;
  height: 18px;
  fill: none;
  stroke: currentColor;
  stroke-width: 1.8;
  stroke-linecap: round;
  stroke-linejoin: round;
}
.reef-lab button:focus-visible {
  outline: 3px solid #ffae40;
  outline-offset: 2px;
  z-index: 3;
}
.reef-lab button:disabled {
  cursor: default;
}
.reef-heading,
.reef-footer,
.reef-track {
  display: flex;
  align-items: center;
  gap: 9px;
}
.reef-heading {
  margin-bottom: 10px;
}
.reef-heading strong {
  font-size: 15px;
  font-weight: 650;
  color: #fff;
}
.reef-heading > span:not(.reef-led) {
  margin-left: auto;
  font-size: 13px;
  color: #c1dfe6;
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}
.reef-led {
  background: #ffb873;
  width: 7px;
  height: 7px;
  border-radius: 100%;
  box-shadow: 0 0 10px #ff9c6844;
}
.reef-on {
  background: var(--reef-accent);
  box-shadow: 0 0 10px #72fff1a1;
}
.reef-heading .reef-reset {
  gap: 4px;
  padding: 5px 7px;
  background: #e5f7ff15;
  border: 1px solid #e5f7ff30;
  font-size: 13px;
}
.reef-reset:disabled {
  opacity: 0.57;
}
.reef-reset svg {
  width: 14px;
  height: 14px;
}
.reef-track {
  margin: 2px 0 14px;
  gap: 6px;
}
.reef-track .reef-slot {
  min-width: 0;
  flex: 1;
  align-self: stretch;
  padding: 7px 5px;
  min-height: 39px;
  gap: 7px;
  border: 1px dashed #8bb9c3;
  color: #b6d7e7;
  background: #09162f55;
  font-size: 13px;
}
.reef-track .reef-filled {
  border: 1px solid var(--reef-accent);
  color: var(--reef-accent);
  background: #102635;
}
.reef-slot b {
  min-width: 18px;
  font-size: 12px;
  padding: 1px 3px;
  border-radius: 5px;
  background: #c8ebff19;
}
.reef-filled b {
  color: var(--reef-ink);
  background: var(--reef-accent);
}
.reef-remove {
  font-size: 17px;
}
.reef-track .reef-arrow {
  width: 14px;
  height: 14px;
  color: #9bc6ce;
}
.reef-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 10px;
}
.reef-grid .reef-tile {
  flex-direction: column;
  justify-content: flex-start;
  background: #0d1e33;
  border: 2px solid #608594;
  min-width: 0;
  overflow: hidden;
  border-radius: 11px;
}
.reef-thumb {
  display: block;
  width: 100%;
  aspect-ratio: 1.83;
  overflow: hidden;
  background: #133453;
}
.reef-name {
  display: grid;
  place-items: center;
  flex-grow: 1;
  text-wrap: balance;
  padding: 8px 4px;
  font-size: 14px;
  font-weight: 560;
}
.reef-badge {
  position: absolute;
  top: 5px;
  right: 5px;
  display: grid;
  place-items: center;
  width: 24px;
  height: 24px;
  background: var(--reef-accent);
  color: #0b2634;
  border-radius: 50%;
  border: 1px solid #133852;
  font-weight: 800;
  font-size: 15px;
}
.reef-badge svg {
  stroke-width: 3;
}
.reef-at-1 .reef-case {
  background:
    linear-gradient(#6ce4c013 1px, transparent 1px),
    linear-gradient(90deg, #6ce4c013 1px, transparent 1px), #0e3c50;
  background-size: 24px 24px;
}
.reef-at-1 .reef-tile {
  background: transparent;
  border: 2px solid transparent;
  padding-top: 4px;
}
.reef-at-1 .reef-thumb {
  width: 66%;
  max-width: 93px;
  aspect-ratio: 1;
  border: 3px solid #85c7c9;
  box-shadow: 0 0 0 3px #112739;
  border-radius: 100%;
}
.reef-at-2 .reef-case {
  background: linear-gradient(150deg, #35455c, #101b31);
}
.reef-at-2 .reef-tile {
  border-width: 3px;
  border-color: #081220;
  box-shadow: 0 1px 0 #93b6c666;
}
.reef-at-2 .reef-slot {
  border-radius: 18px;
}
.reef-at-3 .reef-case,
.reef-at-4 .reef-case {
  background: linear-gradient(165deg, #263246, #121929);
  --reef-accent: #ffdf81;
}
.reef-at-3 .reef-thumb {
  aspect-ratio: 1.57;
}
.reef-at-3 .reef-badge {
  left: 4px;
  right: auto;
}
.reef-at-4 .reef-grid {
  position: relative;
  padding: 14px 0;
  background:
    repeating-linear-gradient(90deg, #8c9dafa1 0 6px, transparent 6px 14px) 0 0/100% 6px no-repeat,
    repeating-linear-gradient(90deg, #8c9dafa1 0 6px, transparent 6px 14px) 0 100%/100% 6px
      no-repeat;
}
.reef-at-4 .reef-tile {
  border-radius: 3px;
}
.reef-at-5 .reef-case {
  --reef-accent: #ffd993;
  background: radial-gradient(ellipse at 25% 50%, #783d45, #2c1c31);
}
.reef-at-5 .reef-table {
  display: grid;
  grid-template-columns: 1fr 1.15fr;
  align-items: center;
  gap: 8px;
}
.reef-proof {
  width: 100%;
  aspect-ratio: 2;
}
.reef-at-5 .reef-grid {
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 8px;
}
.reef-at-5 .reef-tile {
  background: #261829;
  border: 1px solid #b88274;
  padding-top: 11px;
}
.reef-at-5 .reef-name {
  padding: 4px 6px 10px;
}
.reef-tool svg {
  width: 28px;
  height: 28px;
  color: #ffba96;
}
.reef-at-6 .reef-case {
  --reef-accent: #ffd989;
  background: linear-gradient(165deg, #2d2450, #86465f);
}
.reef-at-6 .reef-grid {
  grid-template-columns: repeat(3, minmax(0, 1fr));
}
.reef-at-6 .reef-tile {
  padding: 5px 5px 0;
  border-radius: 3px;
  background: #fff6dc;
  border-color: #fff6dc;
  color: #233652;
}
.reef-grid .reef-picked {
  border-color: var(--reef-accent);
  background: #0e3641;
  color: var(--reef-accent);
  box-shadow:
    0 0 0 1px var(--reef-accent),
    0 5px 16px #01132955;
}
.reef-grid .reef-tile:disabled:not(.reef-picked) {
  opacity: 0.68;
}
.reef-footer {
  justify-content: space-between;
  color: var(--cet-muted, inherit);
  margin-top: 12px;
  font-size: 13px;
}
.reef-footer .reef-shutter {
  color: #fff;
  background: linear-gradient(155deg, #0c8078, #075264);
  font-size: 15px;
  font-weight: 650;
  gap: 7px;
  padding: 11px 17px;
  border-radius: 22px;
  box-shadow: 0 3px 0 #043e50;
}
.reef-shutter svg {
  width: 21px;
  height: 21px;
}
.reef-shutter:disabled {
  opacity: 0.58;
  filter: saturate(0.45);
  box-shadow: none;
}
@container (max-width:560px) {
  .reef-case {
    padding: 10px;
    border-radius: 12px;
  }
  .reef-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 8px;
  }
  .reef-at-5 .reef-table {
    grid-template-columns: 1fr;
  }
  .reef-proof {
    max-width: 307px;
    margin: auto;
  }
  .reef-track {
    gap: 3px;
  }
  .reef-track .reef-slot {
    gap: 3px;
    flex-wrap: wrap;
    padding: 6px 4px;
  }
  .reef-arrow {
    max-width: 10px;
  }
  .reef-slot b {
    font-size: 11px;
    min-width: 16px;
  }
  .reef-remove {
    display: none;
  }
  .reef-name {
    font-size: 13px;
  }
  .reef-at-6 .reef-grid {
    gap: 6px;
  }
  .reef-at-6 .reef-tile {
    padding: 2px 2px 0;
  }
  .reef-at-6 .reef-thumb {
    aspect-ratio: 1.25;
  }
  .reef-at-6 .reef-name {
    padding: 7px 2px;
  }
  .reef-footer {
    gap: 6px;
    font-size: 12px;
  }
  .reef-footer .reef-shutter {
    padding: 10px 13px;
    font-size: 14px;
    flex-shrink: 0;
  }
}
@container (max-width:365px) {
  .reef-heading {
    gap: 6px;
  }
  .reef-heading strong {
    font-size: 14px;
  }
  .reef-track .reef-slot {
    flex-direction: column;
  }
  .reef-at-6 .reef-name {
    font-size: 12px;
  }
}
@media (hover: hover) {
  .reef-grid .reef-tile:not(:disabled):hover {
    border-color: #fff0c1;
  }
  .reef-shutter:not(:disabled):hover {
    filter: brightness(1.15);
  }
  .reef-slot:not(:disabled):hover {
    color: #fff;
  }
}
@media (prefers-reduced-motion: no-preference) {
  .reef-tile,
  .reef-shutter {
    transition:
      transform 0.2s ease,
      background 0.2s ease;
  }
  .reef-tile:active:not(:disabled),
  .reef-shutter:active:not(:disabled) {
    transform: translateY(2px);
  }
  .reef-badge {
    animation: reef-pin 0.22s ease-out;
  }
  .reef-saved::after {
    content: '';
    position: absolute;
    inset: 0;
    background: white;
    pointer-events: none;
    animation: reef-flash 0.46s ease-out forwards;
  }
}
@keyframes reef-pin {
  from {
    transform: scale(0.5);
  }
  to {
    transform: scale(1);
  }
}
@keyframes reef-flash {
  from {
    opacity: 0.46;
  }
  to {
    opacity: 0;
  }
}
</style>
