<script setup lang="ts">
import { computed, ref } from 'vue'
import type { StageProps, StageEvents } from './stageKit'
import ForestVista from './forestParts/ForestVista.vue'
import ForestMap from './forestParts/ForestMap.vue'
import ForestSite from './forestParts/ForestSite.vue'
import ForestBird from './forestParts/ForestBird.vue'
import ForestTape from './forestParts/ForestTape.vue'
import ForestTrace from './forestParts/ForestTrace.vue'
import ForestRecord from './forestParts/ForestRecord.vue'

const props = defineProps<StageProps>()
const emit = defineEmits<StageEvents>()

const stations = { cet4: ['5:12', '5:15', '5:17'], cet6: ['5:13', '5:08', '5:11'] }
const crops = { cet4: ['★ F 4', '4 7 ╱'], cet6: ['★ F ?', '4 7 F'] }
const stamps = ['插下图钉', '锁定声纹', '保存连拍', '确认路线', '查找档案', '装订手账']
const tools = ['录音站表盘', '声纹拼接台', '林间相机', '落脚点连线', '脚环底片', '迁徙手账']
const positions = computed(() => props.order.map((id) => props.selected.indexOf(id) + 1))
const needed = computed(() => props.data.answer.length)
const isFull = computed(() => props.selected.length === needed.value)
const selectedText = computed(() => props.selected.map((id) => props.data.options[id]))
const isMap = computed(() => props.index === 0 || props.index === 3)
const zoom = ref(false)
</script>

<template>
  <ForestVista
    v-if="mode === 'scene'"
    :book="book"
    :index="index"
    :selected="selected"
    :data="data"
    :passed="passed"
    :ending="ending"
  />
  <section
    v-else
    class="forest-board"
    :class="['forest-level-' + index, { 'forest-pass': passed }]"
    :aria-label="tools[index]"
  >
    <header class="forest-tools">
      <strong>{{ tools[index] }}</strong>
      <span v-if="index === 0">站内显示时间</span>
      <span v-else-if="index === 1">依次选取原声</span>
      <button v-else-if="index === 2" type="button" :aria-pressed="zoom" @click="zoom = !zoom">
        <svg
          viewBox="0 0 24 24"
          aria-hidden="true"
          fill="none"
          stroke="currentColor"
          stroke-width="2.2"
        >
          <circle cx="10" cy="10" r="7" />
          <path d="M15 15 L21 21 M6 10 H14" />
          <path v-if="!zoom" d="M10 6 V14" />
        </svg>
        {{ zoom ? '查看全景' : '放大头部' }}
      </button>
      <span v-else-if="index === 3">按停留顺序标记</span>
      <span v-else-if="index === 4">选取对应编号</span>
      <span v-else>勾选可归档的记录</span>
    </header>

    <ForestTape
      v-if="index === 1"
      :selected="selected"
      :length="needed"
      :labels="data.options"
      :passed="passed"
    />
    <div v-else-if="index === 4" class="forest-strips">
      <div v-for="(crop, i) in crops[book]" :key="i">
        <small>0{{ i + 1 }}</small>
        <b>{{ crop }}</b>
      </div>
    </div>

    <div
      class="forest-set"
      :class="{ 'forest-sites': isMap }"
      role="group"
      :aria-label="stage.task"
    >
      <ForestMap v-if="isMap" :order="order" :selected="selected" :index="index" :passed="passed" />
      <button
        v-for="(id, slot) in order"
        :key="id"
        :data-option-id="id"
        type="button"
        class="forest-choice"
        :class="{ 'forest-selected': positions[slot] }"
        :aria-pressed="!!positions[slot]"
        :aria-label="
          data.options[id] +
          (index === 0 ? '，表盘显示' + stations[book][id] : '') +
          (stage.kind === 'order' && positions[slot] ? '，第' + positions[slot] + '位' : '')
        "
        :disabled="passed || (stage.kind !== 'pick' && isFull && !positions[slot])"
        @click="emit('choose', id)"
      >
        <template v-if="isMap">
          <svg class="forest-symbol" viewBox="0 0 100 68" aria-hidden="true">
            <ForestSite :site="data.options[id]" />
          </svg>
          <span class="forest-site-label"
            >{{ data.options[id] }}
            <time v-if="index === 0">{{ stations[book][id] }}</time>
          </span>
        </template>
        <template v-else-if="index === 1">
          <ForestTrace :id="id" />
          <span>{{ data.options[id] }}</span>
        </template>
        <template v-else-if="index === 2">
          <svg
            class="forest-snapshot"
            :viewBox="zoom ? '47 15 80 59' : '0 0 200 131'"
            aria-hidden="true"
          >
            <rect
              width="200"
              height="131"
              :fill="['#9cb9a0', '#7e9d80', '#859fa1', '#b1aa79'][id]"
            />
            <circle cx="54" cy="27" r="27" fill="#fff8bd" opacity=".37" />
            <circle cx="76" cy="28" r="15" fill="#f4efbc" opacity=".3" />
            <path d="M0 65 Q45 94 79 77 T203 48 V131 H0Z" fill="#3b6353" opacity=".5" />
            <path
              d="M0 13 Q39 6 56 30 Q36 31 0 13 M167 0 Q162 37 138 38 Q145 3 167 0 M200 33 Q178 21 154 51 Q196 61 200 33"
              fill="#355c4c"
            />
            <path d="M-4 124 Q88 94 209 120" fill="none" stroke="#594734" stroke-width="10" />
            <path d="M-4 119 Q88 89 209 115" fill="none" stroke="#ac9262" stroke-width="2" />
            <g :transform="zoom ? '' : id % 2 === 0 ? '' : 'translate(200 0) scale(-1 1)'">
              <ForestBird
                :mark="data.options[id].includes('眼上') ? 'brow' : 'throat'"
                transform="translate(95 105) scale(.8)"
              />
            </g>
            <path
              v-if="!zoom"
              d="M10 23 V10 H25 M175 10 H190 V23 M10 107 V121 H25 M175 121 H190 V107"
              fill="none"
              stroke="#fff6cc"
              stroke-width="2"
            />
          </svg>
          <span>{{ data.options[id] }}</span>
        </template>
        <template v-else-if="index === 4">
          <span class="forest-band">{{ data.options[id] }}</span>
        </template>
        <template v-else>
          <ForestRecord :label="data.options[id]" />
          <span>{{ data.options[id] }}</span>
        </template>
        <span v-if="positions[slot]" class="forest-check" aria-hidden="true">
          <template v-if="stage.kind === 'order'">{{ positions[slot] }}</template>
          <svg v-else-if="index === 0" viewBox="0 0 20 20">
            <path d="M10 18 Q-3 2 10 2 Q23 2 10 18Z" fill="currentColor" />
            <circle cx="10" cy="8" r="2.6" fill="#994326" />
          </svg>
          <svg v-else viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="2.6">
            <path d="M3 10 L8 15 L17 5" />
          </svg>
        </span>
      </button>
    </div>

    <div v-if="index === 3" class="forest-route" aria-label="飞行路线">
      <span v-for="n in needed" :key="n">{{ selectedText[n - 1] || '第' + n + '站' }}</span>
    </div>
    <footer class="forest-controls">
      <span role="status"
        >{{ passed ? '已记录' : stage.kind === 'order' ? '已排序' : '已选' }}
        {{ selected.length }} / {{ needed }}</span
      >
      <button
        class="forest-reset"
        type="button"
        :disabled="!selected.length || passed"
        @click="emit('clear')"
      >
        清空
      </button>
      <button
        class="forest-submit"
        type="button"
        data-submit
        :disabled="!isFull || passed"
        @click="emit('submit')"
      >
        {{ passed ? '已归档' : stamps[index] }}
      </button>
    </footer>
    <small v-if="stage.kind !== 'pick' && isFull && !passed" class="forest-revise"
      >点已选项可撤回，再选其他内容。</small
    >
  </section>
</template>

<style scoped>
.forest-board {
  --forest-ink: light-dark(#22453a, #f5f2d7);
  --forest-note: light-dark(#4d6458, #bccbbb);
  --forest-paper: light-dark(#fbf6e5, #203b3b);
  --forest-card: light-dark(#fffdf6, #2a4945);
  --forest-tint: light-dark(#dcedd6, #35584a);
  --forest-rule: light-dark(#cbcbac, #567468);
  --forest-active: light-dark(#195c4e, #8de3b1);
  --forest-stamp: #a54328;
  container: forest-board / inline-size;
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 10px;
  box-sizing: border-box;
  padding: clamp(8px, 1.6cqi, 14px);
  background: var(--forest-paper);
  border: 1px solid var(--forest-rule);
  color: var(--forest-ink);
  border-radius: 14px;
  font: inherit;
}
.forest-board * {
  box-sizing: border-box;
}
.forest-board button {
  font: inherit;
  color: inherit;
  background: none;
  border: 0;
  margin: 0;
  line-height: 1.4;
  min-width: 0;
  padding: 0;
}
.forest-board button:enabled {
  cursor: pointer;
}
.forest-board button:focus-visible {
  outline: 3px solid #2f8ac1;
  outline-offset: 2px;
}
.forest-board button:disabled {
  cursor: default;
}
.forest-tools,
.forest-controls {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
}
.forest-tools {
  justify-content: space-between;
  min-height: 25px;
}
.forest-tools strong {
  font-size: 15px;
  letter-spacing: 0.035em;
}
.forest-tools span,
.forest-revise {
  font-size: 13px;
  color: var(--forest-note);
}
.forest-tools button {
  display: inline-flex;
  gap: 4px;
  align-items: center;
  justify-content: center;
  min-height: 35px;
  padding: 0 9px;
  background: var(--forest-tint);
  border-radius: 10px;
  color: var(--forest-active);
  font-weight: 600;
}
.forest-tools svg {
  width: 16px;
  height: 16px;
}
.forest-set {
  display: grid;
  gap: clamp(7px, 1.6cqi, 12px);
  grid-template-columns: repeat(4, minmax(0, 1fr));
}
.forest-set .forest-choice {
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  position: relative;
  gap: 6px;
  padding: 8px 6px;
  background: var(--forest-card);
  border: 2px solid var(--forest-rule);
  font-size: clamp(13px, 2.45cqi, 15px);
  font-weight: 600;
  min-width: 0;
  min-height: 54px;
  border-radius: 10px;
}
.forest-set .forest-choice.forest-selected {
  border-color: var(--forest-active);
  background: var(--forest-tint);
  box-shadow: 0 3px 0 color-mix(in srgb, var(--forest-active) 35%, transparent);
}
.forest-check {
  display: grid;
  place-items: center;
  position: absolute;
  width: 25px;
  height: 25px;
  top: -5px;
  right: -3px;
  border: 2px solid #fff6da;
  border-radius: 50%;
  box-shadow: 0 2px 3px #14292a40;
  color: #fff9d7;
  background: var(--forest-stamp);
  font: 700 14px/1 system-ui;
}
.forest-check svg {
  width: 18px;
  height: 18px;
}
.forest-pass {
  --forest-stamp: #216344;
}
.forest-sites {
  position: relative;
  isolation: isolate;
  min-height: 172px;
  padding: 12px 4px;
  place-items: center;
  gap: 0;
  background-color: #e8e2b7;
  border: 2px solid #b2a77c;
  border-radius: 13px;
  box-shadow: inset 0 0 26px #965e232b;
}
.forest-level-0 .forest-sites {
  grid-template-columns: repeat(3, minmax(0, 1fr));
}
.forest-level-3 .forest-sites {
  grid-template-columns: repeat(2, minmax(0, 1fr));
  min-height: 234px;
  padding: 4px;
}
.forest-sites .forest-choice,
.forest-sites .forest-choice.forest-selected {
  width: min(96%, 126px);
  padding: 5px 0;
  gap: 0;
  background: none;
  border: 0;
  color: #23443c;
  box-shadow: none;
}
.forest-level-0 .forest-choice:nth-child(3) {
  top: -11px;
}
.forest-level-0 .forest-choice:nth-child(2) {
  top: 8px;
}
.forest-level-0 .forest-choice:nth-child(4) {
  top: 13px;
}
.forest-symbol {
  display: block;
  width: min(88%, 96px);
  max-height: 60px;
  filter: drop-shadow(0 2px 0 #fff3bb);
}
.forest-site-label {
  padding: 3px 9px;
  background: #fffae0;
  border-radius: 7px;
  line-height: 1.45;
  box-shadow: 0 2px 0 #88623954;
}
.forest-site-label time {
  display: block;
  font:
    600 14px/1.2 ui-monospace,
    monospace;
}
.forest-selected .forest-site-label {
  background: var(--forest-stamp);
  color: #fffde9;
}
.forest-sites .forest-check {
  right: 6%;
  top: 2px;
  width: 28px;
  height: 28px;
}
.forest-route {
  display: flex;
  align-items: center;
  gap: 24px;
  font-weight: 600;
  font-size: clamp(13px, 2.8cqi, 15px);
}
.forest-route span {
  flex: 1;
  position: relative;
  text-align: center;
  background: var(--forest-tint);
  padding: 6px 0;
  border-radius: 6px;
}
.forest-route span:not(:last-child)::after {
  content: '→';
  position: absolute;
  right: -20px;
  font-weight: 700;
}
.forest-level-1 .forest-trace {
  height: 46px;
}
.forest-level-2 .forest-choice {
  padding: 5px 5px 8px;
  gap: 7px;
  background: #fffaf0;
  color: #203f39;
  border: 2px solid #ded5bf;
  border-radius: 4px;
  box-shadow: 0 2px 4px #263f351a;
  font-size: clamp(12px, 2.15cqi, 14px);
  font-variant-numeric: tabular-nums;
}
.forest-level-2 .forest-choice.forest-selected {
  background: #e2f1d7;
  color: #143c34;
  border-color: #1d6b51;
}
.forest-snapshot {
  width: 100%;
  display: block;
  border-radius: 2px;
  aspect-ratio: 200/131;
  background: #788d67;
}
.forest-strips {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 6px;
  text-align: center;
  border-radius: 9px;
  padding: 13px 6px;
  background:
    repeating-linear-gradient(90deg, #353d38 0 5px, transparent 5px 12px) 0 3px / 100% 6px no-repeat,
    repeating-linear-gradient(90deg, #353d38 0 5px, transparent 5px 12px) 0 calc(100% - 3px) / 100%
      6px no-repeat,
    linear-gradient(#998975 0 10px, #353d38 10px calc(100% - 10px), #998975 calc(100% - 10px));
}
.forest-strips div {
  position: relative;
  border: 3px solid #343e3b;
  border-radius: 6px;
  background: linear-gradient(120deg, #546c62, #344946);
  padding: 13px 0 13px 12px;
  color: #fff1cd;
}
.forest-strips small {
  position: absolute;
  left: 4px;
  top: 2px;
  font-size: 10px;
  letter-spacing: 0.05em;
}
.forest-strips b {
  display: inline-block;
  border-radius: 15% / 9%;
  transform: rotate(-4deg);
  font:
    bold clamp(17px, 4cqi, 24px)/1.8 ui-monospace,
    monospace;
  padding: 0 0.35em;
  color: #413d31;
  background: linear-gradient(90deg, #aa9b70, #f9e4ac, #b6a778);
  box-shadow:
    0 2px 0 #766237,
    0 -2px 0 #e4d6a5;
}
.forest-strips div + div b {
  transform: rotate(5deg);
}
.forest-level-4 .forest-choice {
  min-height: 70px;
  background: light-dark(#e2e7d8, #162e2e);
}
.forest-band {
  display: block;
  background: linear-gradient(95deg, #978052, #ffe9ac 23%, #edce8d 62%, #bda271);
  color: #3d3529;
  border: 1px solid #978054;
  border-top: 3px double #fff4c7;
  border-bottom: 3px double #987947;
  border-radius: 19%/15%;
  box-shadow: 0 4px 4px #263f352d;
  text-shadow: 0 1px 0 #fff1bd;
  font:
    700 clamp(18px, 3.6cqi, 23px)/1.8 ui-monospace,
    monospace;
  letter-spacing: 0.09em;
  padding-inline: 0.6em;
}
.forest-selected .forest-band {
  box-shadow:
    0 0 0 2px #ffe6a1,
    0 5px 7px #263f3575;
}
.forest-level-5 .forest-set {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}
.forest-level-5 .forest-choice {
  flex-direction: row;
  justify-content: flex-start;
  text-align: left;
  padding: 9px 12px;
  gap: clamp(10px, 2cqi, 18px);
  min-height: 84px;
  background-image: repeating-linear-gradient(
    transparent 0 24px,
    color-mix(in srgb, var(--forest-rule) 35%, transparent) 24px 25px
  );
  border-width: 1px 1px 2px 5px;
  border-radius: 5px;
}
.forest-level-5 .forest-selected {
  border-color: var(--forest-active);
}
.forest-level-5 .forest-check {
  height: 32px;
  width: 32px;
  top: -5px;
  right: -3px;
  outline: 2px solid var(--forest-stamp);
  transform: rotate(-12deg);
}
.forest-controls {
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}
.forest-controls span {
  flex: 1;
  font-size: clamp(13px, 2.8cqi, 15px);
  font-weight: 600;
}
.forest-controls button {
  min-height: 41px;
  border-radius: 9px;
  padding-inline: clamp(11px, 2.6cqi, 19px);
  font-weight: 600;
}
.forest-controls .forest-reset {
  background: var(--forest-tint);
}
.forest-controls .forest-submit {
  background: #1b6352;
  color: #fff7d7;
}
.forest-controls button:disabled {
  opacity: 0.59;
}
.forest-controls .forest-submit:disabled {
  background: light-dark(#506b62, #466f61);
  opacity: 0.82;
}
.forest-revise {
  display: block;
  text-align: right;
}
@container forest-board (max-width:540px) {
  .forest-set:not(.forest-sites) {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .forest-level-5 .forest-set {
    grid-template-columns: 1fr;
  }
  .forest-level-5 .forest-choice {
    min-height: 57px;
    padding: 6px 10px;
    font-size: 14px;
  }
}
@container forest-board (max-width:330px) {
  .forest-sites .forest-choice {
    width: 95%;
  }
  .forest-level-2 .forest-choice {
    padding: 4px 2px 7px;
    font-size: 12px;
  }
  .forest-tools span {
    font-size: 12px;
  }
  .forest-controls {
    gap: 6px;
  }
  .forest-controls button {
    padding-inline: 9px;
  }
}
@media (hover: hover) {
  .forest-set .forest-choice:enabled:hover {
    border-color: var(--forest-active);
    transform: translateY(-2px);
  }
  .forest-sites .forest-choice:enabled:hover .forest-site-label {
    outline: 2px solid #1d674f;
  }
  .forest-controls button:enabled:hover,
  .forest-tools button:hover {
    filter: brightness(1.1);
  }
}
@media (prefers-reduced-motion: no-preference) {
  .forest-set .forest-choice {
    transition:
      transform 0.16s ease,
      box-shadow 0.2s ease;
  }
  .forest-check {
    animation: forest-stamp 0.25s ease-out;
  }
  @keyframes forest-stamp {
    from {
      transform: scale(1.24) rotate(15deg);
      opacity: 0.5;
    }
  }
}
</style>
