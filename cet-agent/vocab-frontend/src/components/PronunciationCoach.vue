<script setup lang="ts">
import { ref, watch, onBeforeUnmount, onMounted } from 'vue'
import AgentWorkflow, { type Step } from './AgentWorkflow.vue'
import { speechApi, type CoachMessage, type Conversation } from '@/api/pronunciation'
const props = defineProps<{
  exerciseId: string
  practiceId?: string
  disabled?: boolean
  autoFeedback?: boolean
}>()
const emit = defineEmits<{ (e: 'busy', value: boolean): void; (e: 'feedback'): void }>()
const messages = ref<CoachMessage[]>([]),
  chats = ref<Conversation[]>([]),
  chatId = ref(''),
  question = ref(''),
  error = ref(''),
  notice = ref('')
const busy = ref(false),
  trace = ref<Step[]>([]),
  model = ref('')
type ModelOption = { id: string; name: string }
const models = ref<ModelOption[]>([])
let catalogRevision = 0
async function refreshModels() {
  const revision = ++catalogRevision
  model.value = ''
  models.value = []
  try {
    const catalog = await speechApi<{ default: string; models: ModelOption[] }>('/models', { cache: 'no-store' })
    if (revision !== catalogRevision || !Array.isArray(catalog.models)) return
    models.value = catalog.models
    model.value = models.value.find(item => item.id === catalog.default)?.id ?? models.value[0]?.id ?? ''
  } catch { /* Omit the override and use the configured teaching model. */ }
}
onMounted(() => {
  window.addEventListener('cet-models-updated', refreshModels)
  void refreshModels()
})

const sources = ref<{ title: string; url: string }[]>([])
let controller: AbortController | undefined,
  generation = 0
const autoSeen = new Set<string>()
async function listChats() {
  chats.value = await speechApi<Conversation[]>(
    `/conversations?exercise_id=${encodeURIComponent(props.exerciseId)}&practice_id=${props.practiceId || ''}`
  )
}
async function loadChat(id: string) {
  if (!id) {
    messages.value = []
    trace.value = []
    return
  }
  const data = await speechApi<Conversation>(`/conversations/${id}`)
  if (chatId.value !== id) return
  messages.value = data.messages || []
  trace.value = (messages.value[messages.value.length - 1]?.trace || []) as Step[]
}
function newChat() {
  chatId.value = ''
  messages.value = []
  trace.value = []
  question.value = ''
  error.value = ''
  notice.value = ''
  sources.value = []
}
async function removeChat() {
  if (!chatId.value || !confirm('删除这段教学对话？录音和练习结果不会删除。')) return
  try {
    await speechApi(`/conversations/${chatId.value}`, { method: 'DELETE' })
    newChat()
    await listChats()
  } catch (caught) {
    error.value = (caught as Error).message
  }
}
async function ask(automatic = false) {
  if (busy.value || props.disabled) return
  const asked = automatic
    ? '请结合本次实测曲线、当前目标和已有记忆，给出具体的下一轮练习。'
    : question.value.trim() || '这次应该如何改进？'
  busy.value = true
  emit('busy', true)
  error.value = ''
  notice.value = ''
  trace.value = []
  controller = new AbortController()
  try {
    const response = await fetch('/api/pronunciation/coach-stream', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      credentials: 'same-origin',
      signal: controller.signal,
      body: JSON.stringify({
        question: asked,
        model: model.value || undefined,
        exercise_id: props.exerciseId,
        practice_id: props.practiceId || null,
        conversation_id: chatId.value || null
      })
    })
    if (!response.ok || !response.body) {
      const data = await response.json().catch(() => ({}))
      throw new Error(typeof data.detail === 'string' ? data.detail : '教学请求未完成。')
    }
    const reader = response.body.getReader(),
      decoder = new TextDecoder()
    let buffer = '',
      complete = false
    try {
      while (true) {
        const { done, value } = await reader.read()
        buffer += decoder.decode(value, { stream: !done }).replace(/\r\n/g, '\n')
        let boundary: number
        while ((boundary = buffer.indexOf('\n\n')) !== -1) {
          const block = buffer.slice(0, boundary)
          buffer = buffer.slice(boundary + 2)
          const event = block
              .split('\n')
              .find((l) => l.startsWith('event: '))
              ?.slice(7),
            data = block
              .split('\n')
              .find((l) => l.startsWith('data: '))
              ?.slice(6)
          if (!data) continue
          const payload = JSON.parse(data)
          if (event === 'trace') trace.value = payload.trace
          if (event === 'error') throw new Error(payload.message)
          if (event === 'result') {
            complete = true
            chatId.value = payload.conversation_id
            messages.value.push({
              question: asked,
              answer: payload.answer,
              source: payload.source,
              trace: [...trace.value]
            })
            sources.value = payload.sources || []
            notice.value = payload.notice || ''
            question.value = ''
            emit('feedback')
          }
        }
        if (done) break
      }
      if (!complete) throw new Error('连接中断，尚未收到完整建议。可刷新对话后重试。')
    } finally {
      reader.releaseLock()
    }
    await listChats()
  } catch (caught) {
    if ((caught as Error).name !== 'AbortError') error.value = (caught as Error).message
  } finally {
    busy.value = false
    emit('busy', false)
  }
}
watch(
  () => [props.exerciseId, props.practiceId, props.autoFeedback],
  async () => {
    const run = ++generation
    controller?.abort()
    newChat()
    try {
      await listChats()
      if (run !== generation) return
      if (chats.value[0]) {
        chatId.value = chats.value[0].id
        await loadChat(chatId.value)
      }
      if (
        run === generation &&
        props.autoFeedback &&
        props.practiceId &&
        !autoSeen.has(props.practiceId)
      ) {
        autoSeen.add(props.practiceId)
        await ask(true)
      }
    } catch (caught) {
      if (run === generation) error.value = (caught as Error).message
    }
  },
  { immediate: true }
)
onBeforeUnmount(() => {
  catalogRevision++
  window.removeEventListener('cet-models-updated', refreshModels)
  generation++
  controller?.abort()
  emit('busy', false)
})
</script>
<template>
  <section class="coach-panel" aria-label="多轮发音教学对话">
    <div class="heading">
      <div>
        <h3>把这一次，练明白</h3>
      </div>
      <select v-model="model" aria-label="教学模型" :disabled="busy || disabled || !models.length">
        <option v-if="!models.length" value="">跟随系统设置</option>
        <option v-for="item in models" :key="item.id" :value="item.id">{{ item.name }}</option>
      </select>
    </div>
    <div class="chat-controls">
      <select
        v-model="chatId"
        aria-label="选择历史教学对话"
        :disabled="busy || disabled"
        @change="loadChat(chatId).catch((e) => (error = e.message))"
      >
        <option value="">当前新对话</option>
        <option v-for="chat in chats" :key="chat.id" :value="chat.id">
          {{ chat.title }}
        </option></select
      ><button :disabled="busy || disabled" @click="newChat">新对话 ＋</button
      ><button v-if="chatId" :disabled="busy || disabled" @click="removeChat">删除对话</button>
    </div>
    <div v-if="messages.length" class="coach-answer" role="log" aria-live="polite">
      <article v-for="(message, i) in messages" :key="message.id || i" class="chat-turn">
        <p class="question">你：{{ message.question }}</p>
        <p class="answer">{{ message.answer }}</p>
      </article>
    </div>
    <p v-else class="caption">
      可以问“这次哪里该调整？”或“Explain in English”。
    </p>
    <form class="composer" @submit.prevent="ask()">
      <input
        v-model="question"
        aria-label="发音练习问题"
        placeholder="继续追问这段曲线，或询问下一轮怎么练"
        maxlength="1000"
        :disabled="busy || disabled"
      /><button class="send" :disabled="busy || disabled">
        {{ busy ? '正在解读…' : '生成练习建议' }}
      </button>
    </form>
    <p v-if="notice" class="caption" role="status">{{ notice }}</p>
    <p v-if="error" role="alert" class="error">{{ error }}</p>
    <div v-if="sources.length" class="sources">
      <span>教学资料：</span
      ><a
        v-for="source in sources"
        class="art-link"
        :key="source.url"
        :href="source.url"
        target="_blank"
        rel="noopener noreferrer"
        >{{ source.title }}</a
      >
    </div>
    <AgentWorkflow :trace="trace" :busy="busy" teaching />
  </section>
</template>
<style scoped>
.coach-panel {
  border: 1px solid var(--cet-line);
  border-radius: 18px;
  background: var(--cet-surface);
  padding: 24px;
  min-width: 0;
}
.heading {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  align-items: center;
}
.heading select {
  min-width: 0;
  max-width: 100%;
  text-overflow: ellipsis;
}
h3 {
  font-size: 19px;
  margin: 7px 0 0;
}
small,
.caption,
.sources {
  font-size: 12px;
  color: var(--cet-muted);
  line-height: 1.9;
}
.chat-controls,
.composer {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  margin: 16px 0;
}
.chat-controls select {
  flex: 1;
  min-width: 0;
}
.composer input {
  flex: 1;
  min-width: 150px;
}
select,
input,
button {
  font: inherit;
  font-size: 12px;
  border: 1px solid var(--cet-line);
  border-radius: 9px;
  padding: 9px;
  background: var(--cet-surface);
  color: var(--cet-text);
}
button {
  cursor: pointer;
}
.send {
  background: var(--cet-brand);
  color: white;
  border-color: var(--cet-brand);
}
button:disabled {
  opacity: 0.5;
  cursor: default;
}
.coach-answer {
  max-height: 520px;
  overflow-y: auto;
  overflow-wrap: anywhere;
}
.chat-turn {
  padding: 10px 0 15px;
  border-bottom: 1px solid var(--cet-line);
  font-size: 13px;
  line-height: 1.9;
}
.question {
  color: var(--cet-brand);
  white-space: pre-wrap;
}
.chat-turn span {
  font-size: 11px;
  color: var(--cet-muted);
}
.answer {
  white-space: pre-wrap;
}
.sources {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
  margin: 14px 0;
}
.sources a {
  color: var(--cet-brand);
}
.error {
  font-size: 13px;
  color: #b42318;
}
.workflow {
  margin-top: 18px;
}
@media (max-width: 550px) {
  .coach-panel {
    padding: 16px;
  }
  .heading {
    align-items: start;
    flex-direction: column;
  }
  .composer {
    flex-direction: column;
  }
}
</style>
