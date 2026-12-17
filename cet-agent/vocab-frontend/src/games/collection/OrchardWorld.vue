<script setup lang="ts">
import { computed, ref } from 'vue'
import type { StageProps, StageEvents } from './stageKit'
import OrchardScene from './orchardParts/OrchardScene.vue'
import OrchardGoods from './orchardParts/OrchardGoods.vue'
import OrchardLoad from './orchardParts/OrchardLoad.vue'

const props = defineProps<StageProps>()
const emit = defineEmits<StageEvents>()
const actions = [
  ['茶馆果篮', '点选两筐水果放入篮中', '送去茶馆', '茶馆已签收'],
  ['苹果计数台', '点一篮清点，换篮可直接重选', '交给老师', '苹果已分好'],
  ['河岸野餐布', '带上两份合适的包装', '打包带走', '野餐包已取走'],
  ['面包房货车', '按装车顺序点选，先装最里面', '发车送货', '货车已出发'],
  ['舞台凭条簿', '点选两张凭条，盖章核对', '交给乐队', '乐队已签收']
]
const action = computed(() => actions[props.index])
const size = computed(() => props.data.answer.length)
const full = computed(() => props.selected.length === size.value)
const labels = computed(() => props.selected.map((id) => props.data.options[id]))
const ordered = computed(() => props.stage.kind === 'order')
const dragId = ref<number>()
const over = ref(false)
function blocked(id: number) {
  return props.passed || (props.stage.kind !== 'pick' && full.value && !props.selected.includes(id))
}
function startDrag(e: DragEvent, id: number) {
  if (blocked(id) || props.selected.includes(id) || !e.dataTransfer) return
  dragId.value = id
  e.dataTransfer.effectAllowed = 'copy'
  e.dataTransfer.setData('text/plain', props.data.options[id])
}
function resetDrag() {
  over.value = false
  dragId.value = undefined
}
function acceptDrop() {
  const id = dragId.value
  if (id !== undefined && !blocked(id) && !props.selected.includes(id)) emit('choose', id)
  resetDrag()
}
</script>

<template>
  <OrchardScene
    v-if="mode === 'scene'"
    :book="book"
    :index="index"
    :labels="labels"
    :size="size"
    :ready="passed || ending"
    :ending="ending"
  />
  <section v-else class="orch-board" :aria-label="action[0]">
    <div class="orch-content" :class="{ 'orch-done': passed }">
      <header class="orch-header">
        <span class="orch-heading">{{ action[0] }}</span>
        <span class="orch-count" aria-live="polite">{{
          passed ? action[3] : '已选 ' + selected.length + ' / ' + size
        }}</span>
      </header>
      <div class="orch-rack">
        <button
          v-for="id in order"
          :key="id"
          type="button"
          :data-option-id="id"
          class="orch-goods"
          :aria-pressed="selected.includes(id)"
          :disabled="blocked(id)"
          :draggable="!blocked(id) && !selected.includes(id)"
          @dragstart="startDrag($event, id)"
          @dragend="resetDrag"
          @click="emit('choose', id)"
        >
          <OrchardGoods :index="index" :label="data.options[id]" />
          <span>{{ data.options[id] }}</span>
          <span v-if="selected.includes(id)" class="orch-mark" aria-hidden="true">{{
            ordered ? selected.indexOf(id) + 1 : '✓'
          }}</span>
        </button>
      </div>
      <div
        class="orch-dock"
        :class="{ 'orch-over': over, 'orch-dragging': dragId !== undefined }"
        @dragover.prevent="over = dragId !== undefined"
        @dragleave.self="over = false"
        @drop.prevent="acceptDrop"
      >
        <figure>
          <OrchardLoad :index="index" :size="size" :labels="labels" :ready="passed" />
          <figcaption v-if="ordered">
            <span>车厢深处</span><i aria-hidden="true"></i><span>后门</span>
          </figcaption>
        </figure>
        <div class="orch-picks">
          <div v-if="selected.length" class="orch-picked" aria-live="polite">
            <button
              v-for="(id, i) in selected"
              type="button"
              :key="id"
              :disabled="passed"
              :aria-label="(passed ? '已交付' : '移除') + data.options[id]"
              @click="emit('choose', id)"
            >
              <b v-if="ordered">{{ i + 1 }}</b
              >{{ data.options[id] }}<span v-if="!passed" aria-hidden="true">×</span>
            </button>
          </div>
          <span v-if="!passed" class="orch-note">
            <template v-if="dragId !== undefined">松开放入{{ action[0] }}</template>
            <template v-else-if="full && stage.kind !== 'pick'">点已选项可取回，再换一份</template>
            <template v-else>{{ action[1] }}</template>
          </span>
        </div>
      </div>
      <footer class="orch-actions">
        <button
          class="orch-clear"
          type="button"
          :disabled="passed || !selected.length"
          @click="emit('clear')"
        >
          重新选
        </button>
        <button
          type="button"
          class="orch-submit"
          data-submit
          :disabled="passed || !full"
          @click="emit('submit')"
        >
          {{ passed ? '✓ ' + action[3] : action[2] }}
          <svg
            v-if="!passed"
            viewBox="0 0 20 20"
            width="18"
            height="18"
            fill="none"
            stroke="currentColor"
            stroke-width="2"
            stroke-linecap="round"
            stroke-linejoin="round"
            aria-hidden="true"
          >
            <path d="M3 10h14m-6-6 6 6-6 6" />
          </svg>
        </button>
      </footer>
    </div>
  </section>
</template>

<style scoped>
.orch-board {
  --orch-ink: #583621;
  --orch-back: #fff6de;
  --orch-shelf: #f6dfb6;
  --orch-rim: #dab782;
  --orch-picked: #fff6cf;
  --orch-muted: #76553a;
  --orch-leaf: #12674d;
  --orch-shade: #ca9859;
  container-type: inline-size;
  color: var(--orch-ink);
}
:global(html[data-theme='dark'] .orch-board) {
  --orch-ink: #ffebc9;
  --orch-back: #2a2824;
  --orch-shelf: #403226;
  --orch-rim: #72563c;
  --orch-picked: #284a3d;
  --orch-muted: #ebc89e;
  --orch-leaf: #88dcc0;
  --orch-shade: #443629;
}
.orch-board * {
  box-sizing: border-box;
}
.orch-board button {
  font: inherit;
  line-height: 1.4;
  cursor: pointer;
  color: inherit;
  background: transparent;
  border: none;
  margin: 0;
  padding: 0;
  touch-action: manipulation;
}
.orch-board button:disabled {
  cursor: default;
}
.orch-board button:focus-visible {
  outline: 3px solid #2681cb;
  outline-offset: 3px;
}
.orch-content {
  border-radius: 17px;
  border: 1px solid var(--orch-rim);
  background: var(--orch-back);
  padding: clamp(9px, 2cqi, 17px);
  font-size: 14px;
  display: grid;
  gap: 12px;
}
.orch-header,
.orch-actions {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
}
.orch-heading {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 800;
  font-size: 16px;
}
.orch-heading::before {
  content: '';
  background: var(--orch-leaf);
  width: 17px;
  height: 12px;
  border-radius: 14px 1px;
  transform: rotate(-14deg);
}
.orch-count {
  color: var(--orch-leaf);
  font-size: 13px;
  font-weight: 750;
  font-variant-numeric: tabular-nums;
}
.orch-rack {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: clamp(6px, 1.8cqi, 14px);
}
.orch-rack .orch-goods {
  display: flex;
  position: relative;
  flex-direction: column;
  align-items: center;
  justify-content: space-between;
  border: 1.5px solid var(--orch-rim);
  box-shadow: 0 3px var(--orch-shade);
  padding: 3px 2px 7px;
  background: linear-gradient(to bottom, var(--orch-shelf), var(--orch-back) 80%);
  border-radius: 12px;
  font-size: clamp(12px, 2.7cqi, 15px);
}
.orch-rack .orch-goods[aria-pressed='true'] {
  background: var(--orch-picked);
  border-color: var(--orch-leaf);
  box-shadow: 0 3px var(--orch-leaf);
  color: var(--orch-leaf);
}
.orch-goods > span:first-of-type {
  font-weight: 750;
}
.orch-goods svg {
  width: min(92%, 130px);
  display: block;
  pointer-events: none;
}
.orch-goods[draggable='true'] {
  cursor: grab;
}
.orch-goods .orch-mark {
  position: absolute;
  right: 3px;
  top: 3px;
  display: grid;
  place-items: center;
  width: 22px;
  height: 22px;
  border-radius: 50%;
  background: #116446;
  color: #fffbe8;
  font-size: 13px;
  font-weight: 800;
  box-shadow: 0 0 0 2px #fff1c9;
}
.orch-dock {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: clamp(10px, 2cqi, 23px);
  border-radius: 10px;
  min-height: 108px;
  margin-top: 3px;
  padding: 7px 10px;
  border: 1px dashed var(--orch-rim);
  background:
    repeating-linear-gradient(0deg, transparent 0 24px, #a9641e14 24px 25px), var(--orch-shelf);
}
.orch-dock.orch-dragging {
  border: 1px dashed var(--orch-leaf);
}
.orch-dock.orch-dragging * {
  pointer-events: none;
}
.orch-dock.orch-over {
  background: var(--orch-picked);
  outline: 2px solid var(--orch-leaf);
}
.orch-dock figure {
  margin: 0;
  width: min(46%, 286px);
  flex-shrink: 0;
}
.orch-dock figure svg {
  display: block;
  width: 100%;
}
.orch-dock figcaption {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 0 5%;
  font-size: 12px;
  color: var(--orch-muted);
}
.orch-dock figcaption i {
  flex: 1;
  height: 1px;
  background: currentColor;
  position: relative;
}
.orch-dock figcaption i::after {
  content: '';
  position: absolute;
  right: 0;
  top: -3px;
  width: 6px;
  height: 6px;
  border-top: 1px solid;
  border-right: 1px solid;
  transform: rotate(45deg);
}
.orch-picks {
  display: grid;
  gap: 7px;
  width: min(54%, 350px);
  min-width: 0;
}
.orch-picked {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}
.orch-picked button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 5px;
  border-radius: 9px;
  background: var(--orch-back);
  min-height: 36px;
  font-size: 13px;
  font-weight: 700;
  padding: 4px 8px;
}
.orch-picked b {
  font-weight: 800;
  color: var(--orch-leaf);
}
.orch-picked button span {
  font-size: 18px;
  color: var(--orch-muted);
}
.orch-note {
  font-size: 13px;
  color: var(--orch-muted);
  line-height: 1.5;
}
.orch-actions .orch-clear,
.orch-actions .orch-submit {
  font-weight: 750;
  border-radius: 11px;
  min-height: 42px;
  padding: 5px 18px;
}
.orch-actions .orch-clear {
  border: 1px solid var(--orch-rim);
}
.orch-actions .orch-submit {
  background: #156b4e;
  color: #fff7dd;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  min-width: 40%;
}
.orch-actions button:disabled {
  opacity: 0.62;
}
.orch-done .orch-submit:disabled {
  opacity: 1;
}
@media (hover: hover) {
  .orch-goods:enabled:hover {
    border-color: var(--orch-leaf);
  }
  .orch-actions .orch-submit:enabled:hover {
    background: #105039;
  }
  .orch-picked button:enabled:hover,
  .orch-actions .orch-clear:enabled:hover {
    background: var(--orch-picked);
    color: var(--orch-leaf);
  }
}
@media (prefers-reduced-motion: no-preference) {
  .orch-goods:enabled,
  .orch-goods svg {
    transition: transform 0.2s ease;
  }
  .orch-goods:enabled:hover svg {
    transform: translateY(-4px) rotate(-3deg);
  }
  .orch-goods:enabled:active {
    transform: translateY(2px);
  }
}
@container (max-width: 520px) {
  .orch-dock {
    flex-direction: column;
    gap: 4px;
    padding: 7px 3px;
    min-height: 139px;
  }
  .orch-dock figure {
    width: min(88%, 245px);
  }
  .orch-picks {
    width: 100%;
    justify-items: center;
    gap: 4px;
    text-align: center;
  }
  .orch-picked {
    justify-content: center;
    gap: 4px;
  }
  .orch-picked button {
    min-height: 35px;
    gap: 3px;
    padding: 3px 6px;
  }
  .orch-note {
    font-size: 12px;
  }
  .orch-actions .orch-submit {
    flex: 1;
  }
}
@container (max-width: 410px) {
  .orch-rack {
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 9px;
  }
  .orch-goods svg {
    width: 80px;
  }
  .orch-rack .orch-goods {
    font-size: 13px;
  }
}
</style>
