<script setup lang="ts">
import { computed } from 'vue'
import type { StageProps, StageEvents } from './stageKit'
import RailPanorama from './railParts/RailPanorama.vue'
import RailToken from './railParts/RailToken.vue'

const props = defineProps<StageProps>()
const emit = defineEmits<StageEvents>()
const steps = [
  { shape: 'sign', title: '推车换台', action: '推车上站台', done: '家书已上车' },
  { shape: 'car', title: '接挂车厢', action: '鸣笛发车', done: '邮列已出发' },
  { shape: 'bag', title: '装入卸货车', action: '卸下邮袋', done: '交接完毕' },
  { shape: 'seal', title: '比对投递卡', action: '调取卡片', done: '找到投递卡' },
  { shape: 'meet', title: '约定接车', action: '通知司机', done: '已接到邮车' },
  { shape: 'house', title: '投递家书', action: '送出家书', done: '家书已送达' },
  { shape: 'lamp', title: '编排灯语', action: '依次点灯', done: '收到回信' }
] as const
const step = computed(() => steps[props.index]!)
const required = computed(() => props.data.answer.length)
const full = computed(() => props.selected.length === required.value)
const ordered = computed(() => props.stage.kind === 'order')
const instructions = computed(() =>
  ordered.value ? '按顺序点选' : props.stage.kind === 'multi' ? '多选' : '单选'
)
const slots = computed(() => Array.from({ length: required.value }, (_, i) => props.selected[i]))
const lights = ['#fffdea', '#7cffbd', '#71ceff', '#ff7872']
const wagon = computed(() => {
  const choice = props.selected[0]
  return choice === undefined ? 0.045 : (props.order.indexOf(choice) + 0.5) / props.order.length
})
function locked(id: number) {
  return props.passed || (props.stage.kind !== 'pick' && full.value && !props.selected.includes(id))
}
function announce(id: number) {
  const rank = props.selected.indexOf(id)
  return props.data.options[id] + (ordered.value && rank !== -1 ? '，第 ' + (rank + 1) + ' 位' : '')
}
</script>

<template>
  <RailPanorama
    v-if="mode === 'scene'"
    :book="book"
    :index="index"
    :selected="selected"
    :passed="passed"
    :ending="ending"
  />
  <section
    v-else
    class="rail-panel"
    :class="['rail-' + step.shape, { 'rail-done': passed }]"
    :aria-label="step.title"
  >
    <div class="rail-console">
      <div class="rail-heading">
        <div class="rail-head-text">
          <strong>{{ step.title }}</strong>
          <span>{{ instructions }}</span>
        </div>
        <div class="rail-count" aria-live="polite">
          <span class="rail-value">{{ selected.length }}</span> / {{ required }}
        </div>
      </div>

      <div v-if="index === 1" class="rail-train" aria-label="从车头到车尾">
        <div class="rail-track">
          <RailToken shape="engine" class="rail-loco" />
          <div v-for="(id, i) in slots" :key="i" class="rail-coupler">
            <RailToken
              v-if="id !== undefined"
              :key="id"
              shape="car"
              :id="id"
              class="rail-attached"
            />
            <span v-else class="rail-placeholder">{{ i + 1 }}</span>
          </div>
        </div>
        <div class="rail-train-labels">
          <span>车头</span>
          <span v-for="(id, i) in slots" :key="i">{{
            id === undefined ? '待挂' : data.options[id]
          }}</span>
        </div>
      </div>

      <div v-else-if="index === 2 || index === 4" class="rail-dispatch">
        <RailToken :shape="index === 2 ? 'cart' : 'van'" class="rail-transport" />
        <div class="rail-docket">
          <span v-for="(id, i) in slots" :key="i" :class="{ 'rail-written': id !== undefined }">
            {{ id === undefined ? (index === 2 ? '待装袋' : '待确认') : data.options[id] }}
          </span>
        </div>
      </div>

      <div v-else-if="index === 3" class="rail-document">
        <div class="rail-file"><span>湖站投递卡</span><b>Robin</b></div>
        <div class="rail-imprint">
          <RailToken
            v-if="selected[0] !== undefined"
            :key="selected[0]"
            shape="seal"
            :id="selected[0]"
          />
          <span v-else>待核印</span>
        </div>
      </div>

      <div v-else-if="index === 6" class="rail-windows" aria-label="窗灯点亮顺序">
        <div
          v-for="(id, i) in slots"
          :key="i"
          class="rail-window"
          :style="{
            '--glow': id === undefined ? undefined : lights[id],
            '--delay': i * 0.52 + 's'
          }"
          :class="{ 'rail-on': id !== undefined }"
        >
          <span>{{ i + 1 }}</span
          >{{ id === undefined ? '未点亮' : data.options[id] }}
        </div>
      </div>

      <div class="rail-objects" :style="{ '--count': order.length }">
        <button
          v-for="id in order"
          :key="id"
          class="rail-item"
          type="button"
          :data-option-id="id"
          :aria-label="announce(id)"
          :aria-pressed="selected.includes(id)"
          :disabled="locked(id)"
          @click="emit('choose', id)"
        >
          <span class="rail-icon">
            <RailToken :shape="step.shape" :id="id" :lit="selected.includes(id)" />
          </span>
          <span class="rail-caption">{{ data.options[id] }}</span>
          <span v-if="selected.includes(id)" class="rail-rank" aria-hidden="true">{{
            ordered ? selected.indexOf(id) + 1 : '✓'
          }}</span>
        </button>
      </div>

      <div v-if="index === 0" class="rail-yard" aria-hidden="true">
        <div class="rail-runner" :style="{ '--position': wagon * 100 + '%' }">
          <RailToken shape="cart" />
        </div>
      </div>
      <div v-else-if="index === 5" class="rail-route">
        <RailToken shape="mail" /> <span class="rail-route-line"></span>
        <strong>{{ selected[0] === undefined ? '待定地址' : data.options[selected[0]] }}</strong>
      </div>
    </div>

    <div class="rail-actions">
      <button
        type="button"
        class="rail-reset"
        :disabled="!selected.length || passed"
        @click="emit('clear')"
      >
        <svg
          viewBox="0 0 24 24"
          width="16"
          height="16"
          fill="none"
          stroke="currentColor"
          stroke-width="2.25"
          stroke-linecap="round"
          stroke-linejoin="round"
          aria-hidden="true"
        >
          <path d="M4 10a8.2 8.2 0 1 1 1 7M4 4v6h6" />
        </svg>
        {{ ordered ? '重排' : '清空' }}
      </button>
      <button
        type="button"
        class="rail-submit"
        data-submit
        :disabled="!full || passed"
        @click="emit('submit')"
      >
        {{ passed ? step.done : step.action }}
        <svg v-if="!passed" viewBox="0 0 24 24" width="19" height="19" aria-hidden="true">
          <path
            d="M3 12h17m-6-6 6 6-6 6"
            stroke="currentColor"
            stroke-width="2.3"
            fill="none"
            stroke-linecap="round"
            stroke-linejoin="round"
          />
        </svg>
        <span v-else aria-hidden="true">✓</span>
      </button>
    </div>
  </section>
</template>

<style scoped>
.rail-panel {
  container: rail-deck / inline-size;
  color: light-dark(#263c53, #deecff);
  font-family: inherit;
  line-height: 1.35;
  --rail-paper: light-dark(#fffcf3, #213249);
  --rail-stroke: light-dark(#c2cbd2, #3d5269);
  --rail-ink: light-dark(#365471, #c2dae9);
  --rail-snow: light-dark(#e5eef4, #1a2b40);
  --rail-accent: light-dark(#9a3339, #ffa79c);
  --rail-ring: light-dark(#b93937, #ffb788);
  min-width: 0;
}
.rail-panel *,
.rail-panel *::before,
.rail-panel *::after {
  box-sizing: border-box;
}
.rail-panel button {
  appearance: none;
  font: inherit;
  margin: 0;
  color: inherit;
  letter-spacing: inherit;
  line-height: 1.3;
  border: 0;
  background: none;
  padding: 0;
  cursor: pointer;
  -webkit-tap-highlight-color: transparent;
  touch-action: manipulation;
}
.rail-panel button:disabled {
  cursor: default;
}
.rail-panel button:focus-visible {
  outline: 3px solid light-dark(#015e9d, #ffe497);
  outline-offset: 3px;
  z-index: 2;
}
.rail-console {
  position: relative;
  border-radius: 14px;
  padding: clamp(10px, 2.35cqi, 18px);
  background: linear-gradient(135deg, var(--rail-paper), var(--rail-snow));
  border: 1px solid var(--rail-stroke);
  box-shadow: inset 0 1px 1px #ffffff40;
}
.rail-heading,
.rail-actions,
.rail-head-text,
.rail-count {
  display: flex;
  align-items: center;
  gap: 9px;
}
.rail-heading,
.rail-actions {
  justify-content: space-between;
}
.rail-heading {
  font-size: 14px;
  padding-bottom: 10px;
  border-bottom: 1px dashed var(--rail-stroke);
  margin-bottom: 12px;
}
.rail-head-text strong {
  font-size: 15px;
  font-weight: 740;
}
.rail-head-text span {
  font-size: 12px;
  color: var(--rail-ink);
}
.rail-count {
  border: 1px solid var(--rail-stroke);
  background: var(--rail-paper);
  border-radius: 24px;
  color: var(--rail-ink);
  padding: 2px 11px;
  gap: 5px;
  font-variant-numeric: tabular-nums;
  font-size: 13px;
}
.rail-value {
  font-weight: 800;
  font-size: 15px;
  color: var(--rail-accent);
}
.rail-objects {
  display: grid;
  grid-template-columns: repeat(var(--count), minmax(0, 1fr));
  align-items: stretch;
  gap: clamp(7px, 1.5cqi, 14px);
  margin: auto;
}
.rail-panel .rail-item {
  display: flex;
  align-items: center;
  justify-content: center;
  flex-direction: column;
  min-width: 0;
  position: relative;
  border: 1px solid var(--rail-stroke);
  border-radius: 10px;
  background: var(--rail-paper);
  padding: 7px 2px;
  box-shadow: 0 3px 0 #21303f18;
  font-size: clamp(13px, 2.9cqi, 15px);
  font-weight: 680;
  transition:
    background-color 0.18s,
    box-shadow 0.18s,
    border-color 0.18s,
    transform 0.18s;
}
.rail-icon {
  width: min(100%, 108px);
  display: grid;
  place-items: center;
  aspect-ratio: 4/3;
  transition: transform 0.25s cubic-bezier(0.27, 0.89, 0.36, 1.39);
}
.rail-icon svg {
  display: block;
  width: 100%;
  height: auto;
  overflow: visible;
}
.rail-caption {
  padding: 4px 0 1px;
}
.rail-rank {
  display: grid;
  place-items: center;
  position: absolute;
  top: -4px;
  right: 0;
  width: 23px;
  height: 23px;
  border-radius: 50%;
  color: #fff9e9;
  background: #a03235;
  border: 2px solid #fff4d6;
  box-shadow: 0 2px 4px #30253640;
  font-size: 13px;
  font-weight: 800;
  animation: rail-check 0.3s ease-out both;
}
.rail-panel .rail-item[aria-pressed='true'] {
  background-color: light-dark(#fff1d4, #462d38);
  border-color: var(--rail-ring);
  box-shadow:
    0 0 0 1px var(--rail-ring),
    0 4px 0 #91373c32;
}
.rail-panel .rail-item[aria-pressed='true'] .rail-icon {
  transform: translateY(-3px);
}
.rail-panel .rail-item[aria-pressed='false']:disabled {
  opacity: 0.6;
  filter: saturate(0.58);
}
.rail-actions {
  margin-top: 12px;
}
.rail-panel .rail-reset,
.rail-panel .rail-submit {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: 10px;
  gap: 6px;
  min-height: 42px;
  padding: 9px clamp(13px, 3.5cqi, 24px);
  font-size: 14px;
  font-weight: 660;
  transition:
    transform 0.18s,
    background-color 0.18s;
}
.rail-panel .rail-reset {
  border: 1px solid var(--rail-stroke);
  color: var(--rail-ink);
  background: var(--rail-paper);
}
.rail-panel .rail-submit {
  background: light-dark(#1f5271, #346689);
  color: #fffdf3;
  box-shadow: 0 3px 0 #102f4b;
  min-width: min(48%, 165px);
}
.rail-panel .rail-reset:disabled {
  opacity: 0.55;
}
.rail-panel .rail-submit:disabled {
  color: light-dark(#51677a, #b3c7db);
  background: var(--rail-snow);
  box-shadow: none;
}
.rail-panel.rail-done .rail-submit {
  color: light-dark(#155841, #aff8c8);
  background: light-dark(#d5eee2, #1f463f);
}
.rail-panel button:active:enabled {
  transform: translateY(2px);
}
@media (hover: hover) {
  .rail-panel .rail-item:enabled:hover .rail-icon {
    transform: translateY(-5px) scale(1.04);
  }
  .rail-panel .rail-item:enabled:hover {
    border-color: var(--rail-ring);
  }
  .rail-panel .rail-submit:enabled:hover {
    background: #276891;
  }
  .rail-panel .rail-reset:enabled:hover {
    background: var(--rail-snow);
  }
}

/* Platform gantry and trolley */
.rail-sign .rail-objects {
  position: relative;
  padding-top: 7px;
}
.rail-sign .rail-objects::before {
  content: '';
  position: absolute;
  inset: 0 0 auto;
  height: 6px;
  border-radius: 6px;
  background: linear-gradient(#7993a6, #2b4358);
}
.rail-sign .rail-item {
  background: none;
  border-color: transparent;
  box-shadow: none;
  padding-top: 0;
}
.rail-sign .rail-caption {
  padding: 2px;
}
.rail-yard {
  position: relative;
  height: clamp(35px, 9cqi, 48px);
  margin-top: 4px;
  background: linear-gradient(to top, #7c594f 0 2px, #384358 2px 4px, transparent 4px);
}
.rail-runner {
  position: absolute;
  bottom: 0;
  transform: translateX(-50%);
  height: 100%;
  aspect-ratio: 4/3;
  transition: left 0.52s cubic-bezier(0.3, 0.08, 0.24, 1);
}
.rail-runner svg {
  display: block;
  width: 100%;
  height: 100%;
}
.rail-yard .rail-runner {
  left: max(23px, var(--position));
}
.rail-yard {
  overflow: clip;
}
/* A continuous siding with three empty couplings. */
.rail-train {
  border-radius: 10px;
  background: linear-gradient(#21435c, #2a5169);
  color: #fff4d4;
  margin-bottom: 13px;
  padding: 7px 6px;
}
.rail-track,
.rail-train-labels {
  width: min(100%, 480px);
  margin-inline: auto;
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  text-align: center;
}
.rail-track {
  border-bottom: 4px solid #c09b6a;
  align-items: end;
}
.rail-track svg {
  width: 100%;
  height: auto;
  display: block;
}
.rail-coupler {
  display: grid;
  place-items: center;
  aspect-ratio: 4/3;
}
.rail-placeholder {
  display: grid;
  place-items: center;
  width: 88%;
  height: 68%;
  border-radius: 7px;
  border: 1px dashed #a1c1d8;
  color: #e1eef6;
  font-size: 14px;
}
.rail-attached {
  animation: rail-couple 0.33s ease-out;
}
.rail-train-labels {
  font-size: 12px;
  margin-top: 6px;
  font-weight: 650;
}
.rail-car .rail-icon {
  width: min(100%, 92px);
}
/* Dispatch note and luggage tags */
.rail-dispatch {
  background: #203e54;
  border-radius: 9px;
  color: #eef6fa;
  display: flex;
  align-items: center;
  padding: 3px 9px;
  gap: 8px;
  margin-bottom: 13px;
  min-height: 52px;
}
.rail-transport {
  flex: none;
  width: clamp(36px, 12cqi, 72px);
}
.rail-docket {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 7px;
  flex: 1;
}
.rail-docket span {
  font-size: clamp(12px, 2.8cqi, 14px);
  border: 1px dashed #aecada8c;
  padding: 6px 1px;
  text-align: center;
  line-height: 1.3;
  color: #dae8f2;
  border-radius: 6px;
}
.rail-docket .rail-written {
  background: #fff0c9;
  color: #493630;
  animation: rail-check 0.24s ease-out;
}
.rail-bag .rail-item {
  border-radius: 28px 28px 9px 9px;
}
.rail-bag .rail-icon,
.rail-meet .rail-icon {
  width: min(100%, 92px);
}
.rail-bag .rail-item[aria-pressed='true'] .rail-icon {
  transform: translateY(-6px) rotate(-4deg);
}
.rail-meet .rail-caption {
  font-variant-numeric: tabular-nums;
  letter-spacing: 0.04em;
}
/* Postmark samples and a paper delivery record */
.rail-seal .rail-console {
  background:
    repeating-linear-gradient(
        122deg,
        #91393b 0 10px,
        #e9d7b5 10px 20px,
        #315571 20px 30px,
        #e9d7b5 30px 40px
      )
      0 0 /100% 5px no-repeat,
    linear-gradient(135deg, light-dark(#fff8e1, #283247), light-dark(#eddec0, #1f2b41));
}
.rail-document {
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: #fff0cf;
  color: #633f3b;
  box-shadow:
    0 3px 6px #4e323c28,
    inset 0 0 0 1px #b78d67;
  outline: 1px dashed #b78965;
  outline-offset: -5px;
  border-radius: 4px;
  margin: 2px auto 13px;
  padding: 8px 16px;
  max-width: 370px;
}
.rail-file {
  display: grid;
  font-size: 12px;
  letter-spacing: 0.1em;
}
.rail-file b {
  font:
    italic 28px Georgia,
    serif;
  padding-right: 20px;
  border-bottom: 1px solid #daba94;
}
.rail-imprint {
  display: grid;
  place-items: center;
  width: 80px;
  height: 60px;
}
.rail-imprint span {
  display: grid;
  place-items: center;
  width: 57px;
  height: 57px;
  border-radius: 50%;
  border: 1px dashed #a67c5e;
  font-size: 12px;
}
.rail-imprint svg {
  width: 80px;
  animation: rail-press 0.3s ease-out both;
}
.rail-seal .rail-item {
  color: #503c38;
  background: #fff8dc;
  border-color: #bd956d;
  border-radius: 2px;
  outline: 1px dashed #ae845f;
  outline-offset: -5px;
  padding: 8px 4px;
}
.rail-seal .rail-item[aria-pressed='true'] {
  background: #ffe7ac;
}
.rail-seal .rail-icon {
  width: min(100%, 90px);
}
/* Shoreline photographs */
.rail-house .rail-item {
  border-radius: 3px;
  background: light-dark(#fff, #2b3c54);
  padding: 5px;
}
.rail-house .rail-icon {
  width: 100%;
  background: linear-gradient(#7386ae, #eab4a9 56%, #ffe1b8 64%, #8eacc8 64%, #4c738e);
  border-radius: 2px;
  overflow: hidden;
  aspect-ratio: 1.45;
  max-height: 132px;
}
.rail-house .rail-icon svg {
  width: 78%;
  max-width: 128px;
  filter: drop-shadow(0 3px 2px #25314966);
}
.rail-house .rail-caption {
  padding: 8px 0 4px;
}
.rail-house .rail-item[aria-pressed='true'] .rail-icon {
  transform: rotate(-2deg);
}
.rail-route {
  display: flex;
  align-items: center;
  gap: 9px;
  margin-top: 9px;
  font-size: 14px;
}
.rail-route svg {
  width: 46px;
}
.rail-route-line {
  flex: 1;
  border-top: 2px dashed var(--rail-stroke);
  position: relative;
}
.rail-route-line::after {
  content: '';
  position: absolute;
  right: 0;
  top: -5px;
  width: 8px;
  height: 8px;
  border-top: 2px solid var(--rail-ink);
  border-right: 2px solid var(--rail-ink);
  transform: rotate(45deg);
}
/* Lanterns and the three windows of the return train */
.rail-windows {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: clamp(6px, 2cqi, 16px);
  background: linear-gradient(
    #3b3d54 0 9%,
    #7e2e3b 9% 15%,
    #e7ab6b 15% 18%,
    #a34548 18% 80%,
    #e7ab6b 80% 84%,
    #7e2e3b 84%
  );
  padding: 15px clamp(8px, 4cqi, 32px);
  margin: 0 auto 12px;
  border-radius: 12px;
}
.rail-window {
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 5px;
  background: #18344e;
  color: #d6e7f1;
  border: 3px solid #1e293e;
  box-shadow: 0 0 0 1px #dda25b;
  border-radius: 8px;
  padding: 9px 0;
  font-size: clamp(12px, 3cqi, 15px);
  font-weight: 650;
}
.rail-window span {
  font-size: 12px;
}
.rail-window.rail-on {
  background: var(--glow);
  color: #17263c;
  box-shadow: 0 0 17px color-mix(in srgb, var(--glow) 60%, transparent);
  animation: rail-switch 0.32s ease-out;
}
.rail-done .rail-window.rail-on {
  animation: rail-signal 2.4s var(--delay) ease-out infinite;
}
.rail-lamp .rail-icon {
  width: min(100%, 88px);
}
.rail-lamp .rail-item {
  background: #1b354e;
  color: #f6f7ff;
}
.rail-lamp .rail-item[aria-pressed='true'] {
  background: #2a4b66;
}
@container rail-deck (max-width:510px) {
  .rail-meet .rail-objects {
    grid-template-columns: repeat(6, minmax(0, 1fr));
  }
  .rail-meet .rail-item {
    grid-column: span 2;
  }
  .rail-meet .rail-item:nth-child(4) {
    grid-column: 2 / span 2;
  }
  .rail-meet .rail-icon {
    width: 58px;
  }
  .rail-bag .rail-objects {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .rail-bag .rail-icon {
    width: 75px;
  }
  .rail-house .rail-caption {
    font-size: 13px;
  }
  .rail-seal .rail-objects {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .rail-seal .rail-item {
    flex-direction: row;
    gap: 2px;
  }
  .rail-seal .rail-icon {
    width: 43%;
  }
  .rail-seal .rail-caption {
    font-size: 12px;
  }
}
@container rail-deck (max-width:350px) {
  .rail-seal .rail-item {
    flex-direction: column;
    gap: 0;
  }
  .rail-seal .rail-icon {
    width: 64px;
  }
  .rail-car .rail-item,
  .rail-house .rail-caption,
  .rail-sign .rail-caption {
    font-size: 12px;
  }
  .rail-count {
    padding-inline: 8px;
  }
  .rail-heading {
    gap: 6px;
  }
  .rail-dispatch {
    gap: 5px;
    padding-inline: 5px;
  }
  .rail-docket {
    gap: 4px;
  }
}
@keyframes rail-press {
  0% {
    opacity: 0.3;
    transform: scale(1.32);
  }
  80% {
    transform: scale(0.92);
  }
  100% {
    transform: scale(1);
  }
}
@keyframes rail-check {
  from {
    transform: translateY(-5px);
    opacity: 0;
  }
  to {
    transform: translateY(0);
    opacity: 1;
  }
}
@keyframes rail-couple {
  from {
    transform: translateX(30%);
    opacity: 0.35;
  }
  70% {
    transform: translateX(-3%);
  }
  to {
    transform: translateX(0);
    opacity: 1;
  }
}
@keyframes rail-switch {
  0% {
    filter: brightness(1.9);
  }
  100% {
    filter: brightness(1);
  }
}
@keyframes rail-signal {
  0%,
  35%,
  100% {
    filter: brightness(0.88);
  }
  15% {
    filter: brightness(1.5);
    box-shadow: 0 0 25px var(--glow);
  }
}
@media (prefers-reduced-motion: reduce) {
  .rail-panel * {
    transition: none !important;
    animation: none !important;
  }
}
</style>
