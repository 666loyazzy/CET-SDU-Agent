<script setup lang="ts">
import { computed, type ObjectDirective } from 'vue'
import {
  Check,
  Clock,
  RefreshRight,
  ArrowUp,
  ArrowDown,
  Key,
  Connection,
  Tickets,
  Close
} from '@element-plus/icons-vue'
import { drawCase } from './art'
import type { Puzzle } from './missions'
import type { Step } from './journey'

const props = defineProps<{ puzzle: Puzzle; step: Step; question: string }>()
const emit = defineEmits<{ update: [value: number[]]; submit: [] }>()
const puzzle = computed(() => props.puzzle)
const input = computed(() => props.step.input)
const bags = computed(() => {
  const p = puzzle.value
  if (p.kind !== 'cases') return []
  return [0, 1, 2].map((id) => {
    const blue = id === 2 ? !p.blue : p.blue
    return {
      color: blue ? '#4785df' : '#d9474e',
      clasp: id === 0 ? '#ffb43d' : '#e2e9ef',
      label: (blue ? '蓝牌' : '红牌') + ' · ' + (id === 0 ? '铜锁' : '银锁')
    }
  })
})
const vBag: ObjectDirective<HTMLCanvasElement, (typeof bags.value)[number]> = {
  mounted(el, { value }) {
    drawCase(el, value)
  },
  updated(el, { value, oldValue }) {
    if (value !== oldValue) drawCase(el, value)
  }
}
function select(id: number) {
  emit('update', [id])
  emit('submit')
}
function set(index: number, value: number) {
  const next = input.value.slice()
  next[index] = value
  emit('update', next)
}
function toggle(id: number) {
  emit(
    'update',
    input.value.includes(id) ? input.value.filter((i) => i !== id) : [...input.value, id]
  )
}
const dial = computed(() =>
  puzzle.value.kind === 'clock'
    ? '21:' + String(input.value[0]).padStart(2, '0')
    : 'CH ' + String(input.value[0]).padStart(2, '0')
)
</script>

<template>
  <div class="wharf-task">
    <div class="wharf-question">{{ question }}</div>
    <div v-if="puzzle.kind === 'cases'" class="wharf-cases">
      <button
        v-for="id in step.order"
        :key="id"
        class="wharf-case"
        :disabled="step.excluded.includes(id)"
        @click="select(id)"
      >
        <canvas v-bag="bags[id]" width="60" height="32" aria-hidden="true" />
        <span>{{ bags[id].label }}{{ step.excluded.includes(id) ? ' · 已排除' : '' }}</span>
      </button>
    </div>
    <div v-else-if="puzzle.kind === 'select'" class="wharf-options">
      <button
        v-for="id in step.order"
        :key="id"
        class="wharf-secondary"
        :disabled="step.excluded.includes(id)"
        @click="select(id)"
      >
        <Close v-if="step.excluded.includes(id)" />{{ puzzle.options[id] }}
      </button>
    </div>
    <template v-else-if="puzzle.kind === 'order'">
      <div class="wharf-options wharf-path">
        <button
          v-for="id in step.order"
          :key="id"
          class="wharf-secondary"
          :aria-pressed="input.includes(id)"
          :disabled="!input.includes(id) && input.length >= puzzle.answer.length"
          @click="toggle(id)"
        >
          <b>{{ input.includes(id) ? input.indexOf(id) + 1 : '＋' }}</b
          >{{ puzzle.options[id] }}
        </button>
      </div>
      <div class="wharf-row">
        <button class="wharf-ghost" :disabled="!input.length" @click="emit('update', [])">
          <RefreshRight />重排 · {{ input.length }} / {{ puzzle.answer.length }}
        </button>
        <button
          class="wharf-primary"
          :disabled="input.length !== puzzle.answer.length"
          @click="emit('submit')"
        >
          <Check />确认顺序
        </button>
      </div>
    </template>
    <div v-else-if="puzzle.kind === 'clock' || puzzle.kind === 'channel'" class="wharf-row">
      <div class="wharf-clock">
        <button
          class="wharf-secondary"
          :disabled="input[0] <= (puzzle.kind === 'clock' ? 0 : 1)"
          @click="set(0, input[0] - (puzzle.kind === 'clock' ? 5 : 1))"
        >
          {{ puzzle.kind === 'clock' ? '−5 分' : '−1' }}
        </button>
        <output>{{ dial }}</output>
        <button
          class="wharf-secondary"
          :disabled="input[0] >= (puzzle.kind === 'clock' ? 55 : 9)"
          @click="set(0, input[0] + (puzzle.kind === 'clock' ? 5 : 1))"
        >
          {{ puzzle.kind === 'clock' ? '+5 分' : '+1' }}
        </button>
      </div>
      <button class="wharf-primary" @click="emit('submit')">
        <Clock v-if="puzzle.kind === 'clock'" /><Connection v-else />{{
          puzzle.kind === 'clock' ? '确认时间' : '接通频道'
        }}
      </button>
    </div>
    <div v-else-if="puzzle.kind === 'code'" class="wharf-row">
      <div class="wharf-lock">
        <div v-for="(n, i) in input" :key="i">
          <button :aria-label="'第' + (i + 1) + '位加一'" @click="set(i, (n + 1) % 10)">
            <ArrowUp />
          </button>
          <output>{{ n }}</output>
          <button :aria-label="'第' + (i + 1) + '位减一'" @click="set(i, (n + 9) % 10)">
            <ArrowDown />
          </button>
        </div>
      </div>
      <button class="wharf-primary" @click="emit('submit')"><Key />打开储物柜</button>
    </div>
    <template v-else-if="puzzle.kind === 'pass'">
      <div v-for="(group, i) in [puzzle.ribbons, puzzle.desks]" :key="i" class="wharf-buttons">
        <span class="wharf-caption">{{ i === 0 ? '丝带' : '领取处' }}</span>
        <button
          v-for="(text, id) in group"
          :key="text"
          class="wharf-secondary"
          :aria-pressed="input[i] === id"
          @click="set(i, id)"
        >
          {{ text }}
        </button>
      </div>
      <div>
        <button class="wharf-primary" :disabled="input.includes(-1)" @click="emit('submit')">
          <Tickets />送还通行证
        </button>
      </div>
    </template>
  </div>
</template>
