<script setup lang="ts">
import { computed } from 'vue'
import type { StageProps, StageEvents } from './stageKit'
import NightStudio from './newsParts/NightStudio.vue'
import PressIcon from './newsParts/PressIcon.vue'

const props = defineProps<StageProps>()
const emit = defineEmits<StageEvents>()
const desks = [
  ['采访通讯录', '拨通电话', '原片已传回'],
  ['证词剪辑台', '剪入报道', '目击证词已剪入'],
  ['现场接片台', '拼接胶片', '时间线已锁定'],
  ['数据校对单', '填入座位数', '座位数已入稿'],
  ['夜报校样', '签发选稿', '馆方消息已签发'],
  ['快报排播盘', '预约插播', '快报已排期'],
  ['热线指路图', '发送路线', '听众已收到路线'],
  ['直播混音台', '推送直播', '快讯已播出']
]
const desk = computed(() => desks[props.index])
const limit = computed(() => props.data.answer.length)
const ready = computed(() => props.selected.length === limit.value)
const labels = computed(() => props.selected.map((id) => props.data.options[id]))
const chosen = computed(() => labels.value[0] || '')
const seats = computed(() => Number.parseInt(chosen.value, 10) || 0)
const seconds = computed(() =>
  labels.value.reduce((sum, text) => sum + Number(text.match(/\d+/)?.[0] || 0), 0)
)
const minute = computed(() => Number(chosen.value.split(':')[1]))
const locked = (id: number) =>
  props.passed || (props.stage.kind !== 'pick' && ready.value && !props.selected.includes(id))
const stamp = (id: number) => (props.stage.kind === 'order' ? props.selected.indexOf(id) + 1 : '✓')
const extension = (id: number) => [106, 233, 465, 512][id]
const directions = computed(() => {
  if (props.passed) return desk.value[2]
  if (props.stage.kind === 'pick') return '单选 · 可直接换选'
  return (props.stage.kind === 'multi' ? '多选' : '依次点选') + ' · 再点可撤回'
})
// The map is drawn in the same row-major order as the four shuffled landmarks.
const route = computed(() =>
  [
    '50,50',
    ...props.selected.map((id) => {
      const position = props.order.indexOf(id)
      return (position % 2 ? 75 : 25) + ',' + (position < 2 ? 19 : 81)
    })
  ].join(' ')
)
</script>

<template>
  <NightStudio v-if="mode === 'scene'" :index :passed :ending :selected :data />
  <section
    v-else
    class="nn-desk"
    :class="['nn-desk-' + index, { 'nn-complete': passed }]"
    :aria-label="desk[0]"
  >
    <header class="nn-head">
      <strong><i aria-hidden="true"></i>{{ desk[0] }}</strong>
      <span>{{ directions }}</span>
      <b aria-live="polite">{{ selected.length }} / {{ limit }}</b>
    </header>

    <div v-if="index === 0" class="nn-line nn-monitor" aria-live="polite">
      <svg width="24" height="24" viewBox="0 0 24 24" aria-hidden="true">
        <path
          d="m5 2 4 1 1 5-2 2q2 4 6 6l2-2 5 1 1 4q-1 4-7 2Q4 17 2 6q0-3 3-4"
          fill="currentColor"
        />
      </svg>
      <strong>{{ chosen || '等待接线' }}</strong>
      <span>EXT &nbsp;{{ chosen ? extension(selected[0]) : '— — —' }}</span>
    </div>

    <div v-if="index === 3" class="nn-galley">
      <div class="nn-row">本台快讯&emsp;／&emsp;数字校对</div>
      <div class="nn-count">
        流动阅览车共设读者席 <b aria-live="polite">{{ chosen || '___ 座' }}</b>
      </div>
      <div v-if="seats" class="nn-seats" aria-hidden="true">
        <i v-for="n in seats" :key="n" :style="{ '--nn-d': n * 14 + 'ms' }"></i>
      </div>
      <div v-else class="nn-empty">点选下方数字，预览新闻稿</div>
    </div>

    <div v-if="index === 5" class="nn-tuner nn-monitor">
      <svg viewBox="0 0 132 75" aria-hidden="true">
        <path d="M9 66a57 57 0 0 1 114 0" stroke="#865579" stroke-width="8" fill="none" />
        <g transform="translate(66 66)">
          <path
            v-for="n in 31"
            :key="n"
            :transform="'rotate(' + ((n - 1) * 6 - 90) + ')'"
            :d="(n - 1) % 5 ? 'M0-58v6' : 'M0-61v13'"
            stroke="#ffd696"
            :stroke-width="(n - 1) % 5 ? 1 : 3"
          />
          <path
            v-if="chosen"
            class="nn-needle"
            d="M-3 0 0-54 3 0Z"
            :style="{ transform: 'rotate(' + (minute - 45) * 6 + 'deg)' }"
            fill="#ff8878"
          />
          <circle r="7" fill="#ffbd81" />
        </g>
      </svg>
      <div>
        <small>{{ passed ? '已排期' : '预约时段' }}</small
        ><b aria-live="polite">{{ chosen || '––:––' }}</b>
      </div>
    </div>

    <div v-if="index === 7" class="nn-meter nn-monitor">
      <b aria-live="polite">已编排 {{ seconds }} 秒</b>
      <div aria-hidden="true">
        <i v-for="n in 45" :key="n" :class="{ 'nn-hot': n <= seconds }"></i>
      </div>
    </div>

    <div class="nn-tray" role="group" :aria-label="desk[0]">
      <template v-if="index === 6">
        <svg class="nn-city" viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">
          <path
            d="M-5 3Q12 2 28 44T109 81M-8 72Q26 74 58 23L113 7"
            stroke="#f9e6be"
            stroke-width="5"
            fill="none"
          />
          <path d="M-8 9Q43 84 109 39" stroke="#85b7bd" stroke-width="9" fill="none" />
          <polyline
            :points="route"
            fill="none"
            stroke="#fff2bc"
            stroke-width="8"
            vector-effect="non-scaling-stroke"
          />
          <polyline
            :points="route"
            fill="none"
            stroke="#9f3458"
            stroke-width="4"
            stroke-dasharray="6 3"
            vector-effect="non-scaling-stroke"
          />
        </svg>
        <span class="nn-origin">工厂 · 起点</span>
      </template>
      <button
        v-for="(id, pos) in order"
        :key="id"
        type="button"
        :data-option-id="id"
        :aria-label="data.options[id]"
        :aria-pressed="selected.includes(id)"
        :disabled="locked(id)"
        class="nn-source"
        @click="emit('choose', id)"
      >
        <PressIcon v-if="index === 0 || index === 2 || index === 6" :index :id />
        <span v-if="index === 0" class="nn-ext" aria-hidden="true">EXT {{ extension(id) }}</span>
        <svg v-if="index === 1" viewBox="0 0 144 32" preserveAspectRatio="none" aria-hidden="true">
          <path d="M0 16h144" stroke="currentColor" opacity=".5" />
          <g v-for="n in 46" :key="n" :transform="'translate(' + n * 3 + ' 16)'">
            <path
              :d="
                'M0 0v-' +
                (1 + ((n * 23 + n * n * id + id * 7) % 14)) +
                'M0 0v' +
                (2 + ((n * 19 + n * n + id * 9) % 12))
              "
              stroke="currentColor"
              stroke-width="2"
            />
          </g>
        </svg>
        <small v-if="index === 4" aria-hidden="true"
          >校样 {{ String(pos + 1).padStart(2, '0') }}</small
        >
        <span v-if="index === 7" class="nn-fader" aria-hidden="true"><i></i></span>
        <span class="nn-label">{{ data.options[id] }}</span>
        <span v-if="selected.includes(id)" class="nn-stamp" aria-hidden="true">{{
          stamp(id)
        }}</span>
      </button>
    </div>

    <div v-if="stage.kind !== 'pick'" class="nn-cut" aria-live="polite">
      <strong>{{
        stage.kind === 'order'
          ? ['', '', '接片顺序', '', '', '', '行走顺序', '播出顺序'][index]
          : index === 1
            ? '保留录音'
            : '付印稿'
      }}</strong>
      <div class="nn-slots">
        <span v-for="n in limit" :key="n" :class="{ 'nn-empty-slot': !labels[n - 1] }">
          <b v-if="stage.kind === 'order'">{{ n }}</b
          >{{ labels[n - 1] || '待选' }}
        </span>
      </div>
    </div>
    <footer class="nn-foot">
      <button
        type="button"
        class="nn-reset"
        :disabled="passed || !selected.length"
        @click="emit('clear')"
      >
        清空
      </button>
      <button
        type="button"
        class="nn-send"
        data-submit
        :disabled="!ready || passed"
        @click="emit('submit')"
      >
        {{ passed ? '✓ ' + desk[2] : desk[1] }}
        <svg
          v-if="!passed"
          width="16"
          height="16"
          viewBox="0 0 16 16"
          fill="none"
          stroke="currentColor"
          stroke-width="2"
          aria-hidden="true"
        >
          <path d="M1 8h13m-6-6 6 6-6 6" />
        </svg>
      </button>
    </footer>
  </section>
</template>

<style scoped>
.nn-desk {
  --nn-ink: #472743;
  --nn-wash: #f3e4db;
  --nn-edge: #dbc1bb;
  --nn-white: #fff8ed;
  --nn-dim: #835b63;
  --nn-accent: #873555;
  --nn-action: #953855;
  --nn-gold: #ffd491;
  --nn-deep: #281c37;
  container-type: inline-size;
  min-width: 0;
  display: grid;
  gap: 12px;
  box-sizing: border-box;
  padding: 14px;
  background: var(--nn-wash);
  border: 1px solid var(--nn-edge);
  border-radius: 18px;
  color: var(--nn-ink);
  font-size: 14px;
  line-height: 1.45;
  text-align: left;
}
[data-theme='dark'] .nn-desk {
  --nn-ink: #ffe6cf;
  --nn-dim: #d8b2b7;
  --nn-wash: #30243b;
  --nn-edge: #62455c;
  --nn-white: #423249;
  --nn-accent: #ffb797;
}
.nn-desk * {
  box-sizing: border-box;
}
.nn-desk button {
  font: inherit;
  letter-spacing: normal;
  margin: 0;
  appearance: none;
  cursor: pointer;
  touch-action: manipulation;
  line-height: 1.45;
}
.nn-desk button:disabled {
  cursor: default;
}
.nn-desk button:focus-visible {
  outline: 3px solid #168a9b;
  outline-offset: 3px;
  z-index: 3;
}
.nn-head,
.nn-foot,
.nn-head strong,
.nn-monitor,
.nn-send,
.nn-row {
  display: flex;
  align-items: center;
  gap: 8px;
}
.nn-head {
  flex-wrap: wrap;
}
.nn-head strong {
  font-size: 15px;
}
.nn-head i {
  width: 9px;
  height: 9px;
  background: #d55065;
  border-radius: 50%;
  box-shadow: 0 0 0 3px #d5506522;
}
.nn-complete .nn-head i {
  background: #329985;
  box-shadow: 0 0 0 3px #40887433;
}
.nn-head span,
.nn-empty {
  font-size: 12px;
  color: var(--nn-dim);
}
.nn-head b {
  font:
    700 14px/1.5 ui-monospace,
    monospace;
  white-space: nowrap;
  color: var(--nn-accent);
  margin-left: auto;
}
.nn-monitor {
  background: var(--nn-deep);
  color: var(--nn-gold);
  border-radius: 10px;
  padding: 12px 16px;
  box-shadow: inset 0 3px 5px #15132766;
}
.nn-line span,
.nn-tuner b,
.nn-meter b,
.nn-ext,
.nn-desk-5 .nn-label {
  font-family: ui-monospace, monospace;
  font-variant-numeric: tabular-nums;
}
.nn-line span {
  margin-left: auto;
  white-space: nowrap;
  font-size: 12px;
}
.nn-tray {
  display: grid;
  gap: 10px;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  position: relative;
}
.nn-source {
  position: relative;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  gap: 6px;
  color: var(--nn-ink);
  background: var(--nn-white);
  border: 2px solid var(--nn-edge);
  border-radius: 10px;
  min-width: 0;
  padding: 10px 5px;
  box-shadow: 0 3px 0 #3d142b20;
}
.nn-source[aria-pressed='true'] {
  background: #ffe3ad;
  border-color: #bc674c;
  color: #5e203b;
  box-shadow: inset 0 0 0 1px #ffc861;
}
.nn-source:disabled[aria-pressed='false'] {
  opacity: 0.65;
}
.nn-label {
  font-size: 14px;
  font-weight: 700;
}
.nn-stamp {
  position: absolute;
  right: 4px;
  top: 4px;
  display: grid;
  place-items: center;
  color: #fff5cd;
  background: #8e2f51;
  font-size: 12px;
  font-weight: 900;
  border-radius: 50%;
  width: 20px;
  height: 20px;
  line-height: 1;
}
.nn-desk-0 .nn-source {
  gap: 2px;
  background-image: repeating-linear-gradient(transparent 0 18px, #ad70501a 19px);
}
.nn-desk-0 .nn-source svg {
  width: 60px;
  margin-bottom: 2px;
}
.nn-ext {
  font-size: 10px;
  letter-spacing: 0.12em;
  opacity: 0.85;
}
.nn-desk-1 .nn-source {
  background-color: #402c50;
  border-color: #694366;
  color: #ffe2c3;
  padding: 10px 9px;
  justify-content: space-between;
}
.nn-desk-1 .nn-source svg {
  display: block;
  width: 100%;
  height: 38px;
  color: #e89a9a;
}
.nn-desk-1 .nn-source[aria-pressed='true'] {
  background: #23434c;
  color: #f3ffe0;
  border-color: #63a499;
  box-shadow: inset 0 0 0 2px #93eabb;
}
.nn-desk-1 .nn-source[aria-pressed='true'] svg {
  color: #8ff8c7;
}
.nn-desk-1 .nn-stamp {
  background: #d8f7c2;
  color: #1c5147;
}
.nn-desk-2 .nn-tray {
  background: var(--nn-deep);
  grid-template-columns: repeat(3, minmax(0, 1fr));
  padding: 18px 7px;
  border-radius: 7px;
  gap: 6px;
}
.nn-desk-2 .nn-tray::before,
.nn-desk-2 .nn-tray::after {
  content: '';
  position: absolute;
  inset: 5px 5px auto;
  height: 7px;
  background: repeating-linear-gradient(90deg, #f9c594 0 9px, transparent 9px 16px);
}
.nn-desk-2 .nn-tray::after {
  top: auto;
  bottom: 5px;
}
.nn-desk-2 .nn-source {
  border-radius: 4px;
  border-color: #926682;
  background: #dbc1b3;
  color: #432039;
  padding: 10px 1px;
}
.nn-desk-2 .nn-source svg {
  width: min(75%, 90px);
}
.nn-desk-2 .nn-source[aria-pressed='true'] {
  background: #ffdd91;
  border-color: #fff4c1;
}
.nn-galley {
  background: var(--nn-white);
  border-radius: 4px;
  padding: 12px 16px;
  box-shadow: 0 3px 0 #6a3e5622;
}
.nn-row {
  color: var(--nn-dim);
  border-bottom: 3px double var(--nn-edge);
  font-size: 11px;
  letter-spacing: 0.15em;
  margin-bottom: 10px;
  padding-bottom: 6px;
}
.nn-count {
  font-family: 'Songti SC', serif;
  font-size: clamp(15px, 3.6cqi, 20px);
  font-weight: 700;
  margin-bottom: 8px;
}
.nn-count b {
  white-space: nowrap;
  color: var(--nn-accent);
  border-bottom: 2px solid currentColor;
}
.nn-seats {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  min-height: 20px;
}
.nn-seats i {
  background: var(--nn-accent);
  height: 12px;
  width: 12px;
  border-radius: 3px 3px 1px 1px;
  border-bottom: 3px solid var(--nn-dim);
  box-shadow: 0 2px 0 var(--nn-edge);
}
.nn-seats i:nth-child(5n) {
  margin-right: 6px;
}
.nn-desk-5 .nn-tray {
  grid-template-columns: repeat(auto-fit, minmax(80px, 1fr));
}
.nn-desk-3 .nn-tray {
  grid-template-columns: repeat(4, minmax(0, 1fr));
}
.nn-desk-3 .nn-label,
.nn-desk-5 .nn-label {
  font-size: 17px;
}
.nn-desk-3 .nn-source,
.nn-desk-5 .nn-source {
  padding-inline: 6px;
}
.nn-desk-3 .nn-stamp,
.nn-desk-5 .nn-stamp {
  height: 14px;
  width: 14px;
  font-size: 10px;
}
.nn-desk-4 .nn-source {
  align-items: flex-start;
  justify-content: flex-start;
  text-align: left;
  border-radius: 4px;
  padding: 12px 11px;
  gap: 8px;
}
.nn-desk-4 small {
  font:
    11px/1.5 ui-monospace,
    monospace;
  border-bottom: 1px dashed;
  width: 100%;
  padding-bottom: 5px;
  opacity: 0.85;
}
.nn-desk-4 .nn-label {
  font-family: 'Songti SC', serif;
  font-weight: 800;
  font-size: 16px;
}
.nn-desk-4 .nn-stamp {
  transform: rotate(-8deg);
  border-radius: 3px;
}
.nn-tuner {
  justify-content: center;
  gap: 8%;
  padding: 9px;
}
.nn-tuner svg {
  width: 44%;
  max-width: 160px;
}
.nn-tuner small {
  font-size: 11px;
  letter-spacing: 0.2em;
}
.nn-tuner b {
  display: block;
  font-size: clamp(23px, 6cqi, 38px);
  line-height: 1.2;
  white-space: nowrap;
}
.nn-desk-6 .nn-tray {
  position: relative;
  gap: 50px 12%;
  padding: 9px 5%;
  border-radius: 12px;
  isolation: isolate;
  background-color: #d8b896;
  background-image:
    linear-gradient(35deg, #f4d7b3 10%, transparent 10% 90%, #e4cea5 90%),
    repeating-linear-gradient(50deg, transparent 0 30px, #ecceae 30px 34px),
    repeating-linear-gradient(-40deg, transparent 0 45px, #ecceae 45px 49px);
}
.nn-city {
  position: absolute;
  width: 100%;
  height: 100%;
  inset: 0;
  z-index: -1;
}
.nn-origin {
  position: absolute;
  left: 50%;
  top: 50%;
  transform: translate(-50%, -50%);
  background: #442844;
  color: #fff4ce;
  padding: 5px 14px;
  border-radius: 22px;
  font-size: 12px;
  white-space: nowrap;
}
.nn-desk-6 .nn-source {
  max-width: 170px;
  width: 100%;
  justify-self: center;
  padding: 5px;
  gap: 0;
  flex-direction: row;
}
.nn-desk-6 .nn-source svg {
  width: min(50%, 58px);
}
.nn-desk-6 .nn-source:disabled[aria-pressed='false'] {
  opacity: 0.9;
}
.nn-meter {
  gap: 12px;
  padding: 10px 14px;
}
.nn-meter b {
  white-space: nowrap;
}
.nn-meter div {
  display: flex;
  gap: 2px;
  flex: 1;
  min-width: 0;
}
.nn-meter i {
  flex: 1;
  background: #624363;
  height: 15px;
  border-radius: 1px;
}
.nn-meter .nn-hot {
  background: #88dab9;
}
.nn-meter .nn-hot:nth-child(n + 31) {
  background: #ffc575;
}
.nn-desk-7 .nn-tray {
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 4px;
  border-radius: 10px;
  padding: 7px;
  background: #372540;
}
.nn-desk-7 .nn-source {
  justify-content: flex-start;
  background: #53395b;
  color: #ffe2c8;
  border-color: #73516d;
  padding: 8px 2px;
  border-radius: 5px;
}
.nn-desk-7 .nn-source[aria-pressed='true'] {
  background: #623952;
  color: #ffefbf;
  border-color: #ffe4a1;
}
.nn-desk-7 .nn-label {
  font-size: 13px;
  font-weight: 600;
  text-wrap: balance;
}
.nn-fader {
  width: min(100%, 48px);
  height: 66px;
  position: relative;
  background: repeating-linear-gradient(transparent 0 8px, #b88d9566 8px 10px);
}
.nn-fader::before {
  content: '';
  position: absolute;
  top: 2px;
  bottom: 2px;
  width: 6px;
  border-radius: 4px;
  left: calc(50% - 3px);
  background: #241a30;
}
.nn-fader i {
  position: absolute;
  width: 26px;
  height: 15px;
  bottom: 3px;
  left: calc(50% - 13px);
  background: linear-gradient(#c5938f 45%, #784455 45% 55%, #ad777f 55%);
  box-shadow: 0 3px 0 #25152d;
  border-radius: 2px;
}
.nn-source[aria-pressed='true'] .nn-fader i {
  transform: translateY(-36px);
  background: linear-gradient(#ffd48b 45%, #883c45 45% 55%, #ffc474 55%);
}
.nn-cut {
  display: grid;
  grid-template-columns: max-content 1fr;
  gap: 10px;
  align-items: center;
  font-size: 12px;
}
.nn-slots {
  display: grid;
  gap: 6px;
  grid-auto-flow: column;
  grid-auto-columns: minmax(0, 1fr);
}
.nn-slots span {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 4px;
  min-height: 38px;
  padding: 5px;
  border-radius: 6px;
  background: var(--nn-white);
  font-weight: 600;
  text-align: center;
}
.nn-slots b {
  color: var(--nn-accent);
  font-size: 14px;
}
.nn-slots .nn-empty-slot {
  border: 1px dashed var(--nn-dim);
  color: var(--nn-dim);
  font-weight: 400;
  background: none;
}
.nn-foot {
  justify-content: flex-end;
}
.nn-foot button {
  border: 1px solid var(--nn-edge);
  padding: 10px 16px;
  border-radius: 9px;
  font-weight: 700;
  min-height: 42px;
}
.nn-reset {
  background: transparent;
  color: var(--nn-ink);
}
.nn-foot .nn-send {
  background: var(--nn-action);
  color: #fff5d9;
  border-color: transparent;
  justify-content: center;
}
.nn-foot button:disabled {
  opacity: 0.56;
}
.nn-complete .nn-foot .nn-send {
  background: #275a50;
  color: #fff9cc;
  opacity: 1;
}
@container (min-width:570px) {
  .nn-desk-0 .nn-tray {
    grid-template-columns: repeat(4, minmax(0, 1fr));
  }
  .nn-desk-1 .nn-source {
    flex-direction: row;
    gap: 14px;
    padding: 14px 16px;
  }
  .nn-desk-1 .nn-source svg {
    width: 42%;
  }
  .nn-desk-1 .nn-label {
    flex: 1;
  }
}
@container (max-width:455px) {
  .nn-head {
    gap: 5px 8px;
  }
  .nn-head span {
    order: 3;
    flex: 0 0 100%;
  }
  .nn-cut {
    grid-template-columns: 1fr;
    gap: 6px;
  }
  .nn-line {
    padding: 9px;
  }
  .nn-meter div {
    gap: 1px;
  }
  .nn-desk-5 .nn-source:last-child:nth-child(odd) {
    grid-column: 1/-1;
  }
  .nn-desk-3 .nn-tray,
  .nn-desk-5 .nn-tray {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .nn-desk-6 .nn-source {
    flex-direction: column;
  }
  .nn-desk-7 .nn-tray {
    display: flex;
    flex-direction: column;
  }
  .nn-desk-7 .nn-source {
    flex-direction: row;
    align-items: center;
    gap: 10px;
    padding: 7px 9px;
    min-height: 44px;
  }
  .nn-desk-7 .nn-label {
    font-size: 14px;
  }
  .nn-desk-7 .nn-stamp {
    top: calc(50% - 10px);
  }
  .nn-desk-7 .nn-slots {
    grid-auto-flow: row;
    grid-auto-rows: auto;
    grid-template-columns: 1fr;
  }
  .nn-desk-7 .nn-slots span {
    justify-content: flex-start;
    gap: 9px;
    min-height: 28px;
    padding: 4px 8px;
  }
  .nn-fader {
    height: 22px;
    width: 45px;
    background: repeating-linear-gradient(90deg, transparent 0 7px, #b88d9566 7px 9px);
  }
  .nn-fader::before {
    top: 9px;
    bottom: auto;
    left: 0;
    height: 5px;
    width: 100%;
  }
  .nn-fader i {
    left: 0;
    bottom: 0;
    width: 13px;
    height: 22px;
  }
  .nn-source[aria-pressed='true'] .nn-fader i {
    transform: translateX(32px);
  }
  .nn-send {
    flex: 1;
  }
}
@media (hover: hover) {
  .nn-source:enabled:hover {
    border-color: #cd7555;
    transform: translateY(-2px);
  }
  .nn-foot button:enabled:hover {
    filter: brightness(1.12);
  }
}
@media (prefers-reduced-motion: no-preference) {
  .nn-source,
  .nn-fader i,
  .nn-needle {
    transition:
      transform 0.2s ease,
      background-color 0.18s ease,
      border-color 0.18s ease;
  }
  .nn-stamp {
    animation: nn-imprint 0.2s ease-out;
  }
  .nn-seats i {
    animation: nn-imprint 0.15s ease-out backwards;
    animation-delay: var(--nn-d);
  }
}
@keyframes nn-imprint {
  from {
    opacity: 0;
    scale: 1.5;
  }
  to {
    opacity: 1;
    scale: 1;
  }
}
</style>
