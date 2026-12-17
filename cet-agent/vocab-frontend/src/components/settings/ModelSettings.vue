<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import SpeechControls from './SpeechControls.vue'
import {
  modelSettings,
  type Channel,
  type ModelSettings,
  type ModelUpdate,
  type SpeechOptions,
  type Protocol
} from '@/api/modelSettings'

const protocols: Record<Protocol, string> = {
  openai: 'OpenAI 兼容 · Chat Completions',
  anthropic: 'Anthropic · Messages',
  dashscope: 'DashScope · 语音识别',
  minimax: 'MiniMax · 语音合成',
  edge: 'Edge · 语音合成',
  embeddings: 'OpenAI 兼容 · Embeddings'
}
const sources = { custom: '独立配置', inherited: '继承主文本', environment: '环境变量', default: '系统默认' }
const settings = ref<ModelSettings>()
const current = ref<Channel>()
const draft = ref<ModelUpdate>()
const key = ref('')
const busy = ref<'load' | 'list' | 'save' | 'reset' | 'test' | ''>('')
const feedback = ref('')
const error = ref('')
const confirming = ref(false)

function speechDefaults(protocol: Protocol, voice?: string, male?: string): SpeechOptions {
  const edge = protocol === 'edge'
  return {
    speaking_speed: 1, cet4_speed: 1, cet6_speed: 1.25, narrator_speed: 1,
    listening_female: edge ? voice || 'en-US-JennyNeural' : 'English_intellect_female_1',
    listening_male: edge ? male || 'en-US-GuyNeural' : 'English_Resonant_Man',
    cet6_alt_male: edge ? null : 'Indonesian_casual_reporter_vv2',
    narrator: edge ? voice || 'en-US-JennyNeural' : 'English_radiant_girl'
  }
}

let audition: AbortController | undefined
let player: HTMLAudioElement | undefined
const previewState = ref<'loading' | 'playing' | ''>('')
function stopPreview() {
  audition?.abort()
  audition = undefined
  if (player) {
    player.onended = player.onerror = null
    player.pause()
    URL.revokeObjectURL(player.src)
    player = undefined
  }
  previewState.value = ''
}
onBeforeUnmount(stopPreview)
async function preview(role: string) {
  if (previewState.value) return stopPreview()
  clearFeedback()
  const controller = new AbortController()
  audition = controller
  previewState.value = 'loading'
  try {
    const blob = await modelSettings.preview(role, payload(), controller.signal)
    if (controller.signal.aborted) return
    player = new Audio(URL.createObjectURL(blob))
    player.onended = stopPreview
    player.onerror = () => { stopPreview(); error.value = '无法播放试听音频。' }
    await player.play()
    if (!controller.signal.aborted) previewState.value = 'playing'
  } catch (e) {
    if (controller.signal.aborted) return
    stopPreview()
    error.value = (e as Error).message
  }
}

function keyStatus(channel: Channel) {
  if (channel.protocol === 'edge') return '无需密钥'
  return channel.has_key ? '已有密钥' : '无密钥'
}

const models = ref<string[]>([])
const filter = ref('')
const visibleModels = computed(() => models.value.filter(id =>
  id.toLowerCase().includes(filter.value.trim().toLowerCase())
))
const speechDefault = computed(() => {
  if (draft.value?.protocol === 'minimax') return 'speech-2.8-turbo'
  if (draft.value?.protocol === 'dashscope') return 'qwen-audio-3.0-asr-flash'
  return ''
})
const choices = computed(() => {
  if (models.value.length) return visibleModels.value
  const saved = !endpointChanged.value && !key.value.trim() && current.value?.configured
    ? current.value.model : ''
  return [...new Set([saved, speechDefault.value].filter(Boolean))]
})
function resetModels() {
  models.value = []
  filter.value = ''
  if (draft.value) draft.value.model = ''
}

function clearFeedback() {
  stopPreview()
  feedback.value = ''
  error.value = ''
  confirming.value = false
}

function select(channel: Channel) {
  clearFeedback()
  resetModels()
  current.value = channel
  const { protocol, base_url, model, voice, male_voice } = channel
  draft.value = { revision: settings.value!.revision, protocol, base_url, model: channel.configured ? model : '', voice, male_voice }
  if (channel.id === 'tts') draft.value.speech = channel.speech
    ? { ...channel.speech } : speechDefaults(protocol, voice, male_voice)
  key.value = ''
}

function update(data: ModelSettings, id = 'main') {
  if (!data.channels?.length) throw new Error('未获取到模型通道，请重新加载。')
  settings.value = data
  select(data.channels.find(channel => channel.id === id) ?? data.channels[0])
}

async function load() {
  busy.value = 'load'
  clearFeedback()
  key.value = ''
  try {
    update(await modelSettings.get(), current.value?.id)
  } catch (e) {
    error.value = (e as Error).message
  } finally {
    busy.value = ''
  }
}
onMounted(load)

function switchProtocol(protocol: Protocol) {
  const channel = current.value!
  select(channel)
  if (protocol === channel.protocol) return
  const base = { revision: settings.value!.revision, protocol, base_url: '', model: '' }
  switch (protocol) {
    case 'openai':
      draft.value = { ...base, base_url: 'https://api.openai.com/v1' }
      break
    case 'anthropic':
      draft.value = { ...base, base_url: 'https://api.anthropic.com' }
      break
    case 'edge':
      draft.value = { ...base, voice: 'en-US-JennyNeural', speech: speechDefaults(protocol) }
      break
    case 'minimax':
      draft.value = { ...base, base_url: 'https://api.minimaxi.chat/v1',
        model: '', voice: 'Portuguese_SmartYoungGirl', speech: speechDefaults(protocol) }
      break
    default:
      draft.value = base
  }
}

const endpointChanged = computed(() =>
  draft.value?.protocol !== current.value?.protocol ||
  draft.value?.base_url.trim() !== current.value?.base_url
)
const keyOptional = computed(() => {
  if (!endpointChanged.value && current.value?.has_key) return true
  try {
    const url = new URL(draft.value!.base_url)
    return draft.value?.protocol === 'openai' &&
      (['localhost', '[::1]'].includes(url.hostname) || /^127\.\d+\.\d+\.\d+$/.test(url.hostname))
  } catch {
    return false
  }
})
const keyHint = computed(() => {
  if (key.value.trim()) return '已输入新密钥，点击「保存配置」后生效。'
  if (!endpointChanged.value && current.value?.has_key) return '留空保留已有密钥，输入新密钥可替换。'
  if (keyOptional.value) return '本地 OpenAI 兼容服务可留空。'
  return endpointChanged.value ? '地址或协议已更改，请重新输入密钥。' : '请填写该服务的 API Key。'
})

function payload(listing = false): ModelUpdate {
  const { revision, protocol, base_url, model, voice, speech } = draft.value!
  const body: ModelUpdate = { revision, protocol, base_url: base_url.trim(), model: model.trim() }
  if (protocol !== 'edge') {
    if (!body.base_url) throw new Error('请填写基础 URL。')
    if (!listing && (!model || !choices.value.includes(model))) throw new Error('请先获取模型，再从列表中选择。')
    if (!key.value.trim() && !keyOptional.value) throw new Error(keyHint.value)
    if (key.value.trim()) body.api_key = key.value.trim()
  }
  if (listing) return { ...body, model: '' }
  if (protocol === 'edge' || protocol === 'minimax') {
    body.voice = voice?.trim()
    if (!body.voice) throw new Error('请填写音色 ID。')
    if (!speech || !speech.listening_female.trim() || !speech.listening_male.trim() || !speech.narrator.trim()) {
      throw new Error('请填写听力正文和旁白的音色。')
    }
    const speeds = [speech.speaking_speed, speech.cet4_speed, speech.cet6_speed, speech.narrator_speed]
    if (!speeds.every(n => Number.isFinite(n) && n >= 0.5 && n <= 2)) throw new Error('请将语速设在 0.5 至 2 倍之间。')
    body.speech = { ...speech, cet6_alt_male: speech.cet6_alt_male?.trim() || null }
    if (protocol === 'edge') {
      body.base_url = body.model = ''
      body.male_voice = speech.listening_male.trim()
    }
  }
  return body
}

async function apply(action: 'list' | 'save' | 'test' | 'reset') {
  if (busy.value) return
  clearFeedback()
  busy.value = action
  const { id, title } = current.value!
  try {
    if (action === 'list') {
      const change = payload(true)
      const result = await modelSettings.list(id, change)
      if (!result.models?.length) throw new Error('未获取到模型，请检查服务地址和权限。')
      const previous = draft.value!.model
      resetModels()
      models.value = result.models
      if (models.value.includes(previous)) draft.value!.model = previous
      return
    }
    if (action === 'test') {
      const change = payload()
      const { message } = await modelSettings.test(id, change)
      feedback.value = change.api_key ? message.replaceAll(change.api_key, '***') : message
      return
    }
    const result = action === 'reset'
      ? await modelSettings.reset(id, settings.value!.revision)
      : await modelSettings.save(id, payload())
    update(result, id)
    feedback.value = title + (action === 'reset' ? '已恢复默认配置。' : '已保存。')
    window.dispatchEvent(new Event('cet-models-updated'))
  } catch (e) {
    error.value = (e as Error).message
  } finally {
    busy.value = ''
  }
}
</script>

<template>
  <section class="model-settings" :aria-busy="!!busy">
    <p class="intro"><strong>基础使用只需配置主文本模型。</strong>其他文本通道可继承主文本，语音、向量等专用能力按需配置。</p>
    <p v-if="busy === 'load'" class="notice" role="status">正在读取模型配置…</p>
    <div v-else-if="settings && current && draft" class="workspace">
      <div class="channels" role="group" aria-label="模型通道">
        <button v-for="channel in settings.channels" :key="channel.id" type="button"
          :disabled="!!busy" :aria-pressed="current.id === channel.id"
          @click="channel.id !== current.id && select(channel)">
          <b><i :class="{ ready: channel.configured }" />{{ channel.title }}</b>
          <small>{{ sources[channel.source] }} · {{ keyStatus(channel) }}</small>
        </button>
      </div>
      <label class="mobile-picker">模型通道
        <select :value="current.id" :disabled="!!busy" @change="select(settings.channels[($event.target as HTMLSelectElement).selectedIndex])">
          <option v-for="channel in settings.channels" :key="channel.id" :value="channel.id">
            {{ channel.title }} · {{ sources[channel.source] }} · {{ keyStatus(channel) }}
          </option>
        </select>
      </label>
      <form autocomplete="off" @submit.prevent="apply('save')" @input="clearFeedback">
        <h3>{{ current.title }}
          <span :class="{ ok: current.configured }">{{ current.configured ? '已配置' : '待配置' }}</span>
        </h3>
        <p>{{ current.description }}</p>
        <p class="source">当前来源 · {{ sources[current.source] }} · {{ keyStatus(current) }}</p>
        <fieldset :disabled="!!busy">
          <label>接口协议
            <select :value="draft.protocol" :disabled="current.protocols.length === 1"
              @change="switchProtocol(($event.target as HTMLSelectElement).value as Protocol)">
              <option v-for="protocol in current.protocols" :key="protocol" :value="protocol">{{ protocols[protocol] }}</option>
            </select>
          </label>
          <template v-if="draft.protocol !== 'edge'">
            <label>基础 URL
              <input v-model="draft.base_url" type="url" required spellcheck="false" maxlength="1024"
                placeholder="https://api.example.com/v1" @input="key = ''; resetModels()" />
            </label>
            <div class="key-row">
              <label>API Key
                <input v-model="key" type="password" autocomplete="new-password" autocapitalize="off" maxlength="4096"
                  spellcheck="false" :required="!keyOptional" aria-describedby="key-hint" @input="resetModels"
                  :placeholder="current.has_key && !endpointChanged ? '已设置，密钥不回显' : '输入密钥'" />
              </label>
              <button type="button" class="discover" :disabled="!draft.base_url.trim() || (!keyOptional && !key.trim())"
                @click="apply('list')">{{ busy === 'list' ? '获取中…' : '获取模型' }}</button>
            </div>
            <p id="key-hint">{{ keyHint }}</p>
            <p v-if="error" class="field-error" role="alert">
              {{ error }}
              <button type="button" @click="load">重新加载</button>
            </p>
            <label v-if="models.length > 12">筛选模型
              <input v-model="filter" type="search" placeholder="搜索模型名称" @input="draft.model = ''" />
            </label>
            <label>模型 ID
              <select v-model="draft.model" class="model-choice" required :disabled="!choices.length">
                <option value="" disabled>{{ models.length ? (choices.length ? '请选择模型' : '没有匹配的模型') : (choices.length ? '请选择模型' : '请先点击「获取模型」') }}</option>
                <option v-for="id in choices" :key="id" :value="id">{{ id }}</option>
              </select>
            </label>
            <p v-if="models.length" role="status">已获取 {{ models.length }} 个模型，请选择支持当前任务的模型。</p>
            <p v-else-if="speechDefault">可选择内置语音预设，或从支持模型列表的服务获取。</p>
            <p v-if="current.id === 'embedding'">当前索引为 {{ settings.embedding_dim }} 维，请使用输出维度与索引匹配的模型。</p>
          </template>
          <SpeechControls v-if="draft.speech" :key="draft.protocol"
            v-model:voice="draft.voice" v-model:options="draft.speech" :edge="draft.protocol === 'edge'"
            :preview-state="previewState" @preview="preview" />
          <p v-if="current.source === 'inherited'" class="hint">保存后此通道将独立配置，不再跟随主文本。地址和协议不变时可沿用当前密钥。</p>
          <p v-if="current.testable" class="hint">测试会调用所填服务，可能产生少量费用，不会保存更改。</p>
          <div v-if="confirming" class="controls">
            <p>将删除此通道的独立配置，恢复继承或启动时的设置。</p>
            <button type="button" @click="confirming = false">取消</button>
            <button type="button" class="primary" @click="apply('reset')">确认恢复</button>
          </div>
          <div v-else class="controls">
            <button v-if="current.source === 'custom'" type="button" class="reset" @click="confirming = true">
              {{ busy === 'reset' ? '恢复中…' : '恢复默认' }}
            </button>
            <button v-if="current.testable" type="button" :disabled="!draft.model" @click="apply('test')">
              {{ busy === 'test' ? '测试中…' : '测试连接' }}
            </button>
            <button type="submit" class="primary" :disabled="draft.protocol !== 'edge' && !draft.model">{{ busy === 'save' ? '保存中…' : '保存配置' }}</button>
          </div>
        </fieldset>
        <p v-if="feedback" class="ok" role="status">{{ feedback }}</p>
      </form>
    </div>
    <div v-if="error && (!draft || draft.protocol === 'edge')" class="notice" role="alert">
      {{ error }}
      <button type="button" @click="load">重新加载</button>
    </div>
  </section>
</template>

<style scoped>
.model-settings {
  padding: 0 20px 20px;
  font-size: 14px;
  overflow-wrap: anywhere;
}
.model-settings * { box-sizing: border-box; }
p, h3, fieldset { margin: 0; }
p, small { color: var(--rl-muted); }
.intro { padding: 14px 0; }
.intro strong { color: var(--rl-ink); }
.workspace { display: grid; grid-template-columns: 204px minmax(0,1fr); border: 1px solid var(--rl-line); }
.channels { background: var(--rl-bg); border-right: 1px solid var(--rl-line); }
.mobile-picker { display: none; }
button {
  background: var(--rl-panel);
  border: 1px solid var(--rl-strong-line);
  color: var(--rl-ink);
  padding: 8px 15px;
  font-size: inherit;
  cursor: pointer;
}
button:disabled { cursor: not-allowed; opacity: .6; }
form { min-width: 0; grid-template-columns: minmax(0,1fr); }
.key-row { display: grid; grid-template-columns: minmax(0,1fr) auto; gap: 8px; align-items: end; }
.discover { min-height: 38px; margin: 0 0 5px; border-color: var(--rl-link); color: var(--rl-link); font-weight: 650; }
.model-choice { font-family: var(--rl-mono); text-overflow: ellipsis; }
.channels button {
  display: grid;
  width: 100%;
  text-align: left;
  padding: 7px 14px;
  background: transparent;
  border: none;
  border-bottom: 1px solid var(--rl-line);
}
.channels button:last-child { border-bottom: 0; }
.channels button[aria-pressed=true] {
  background: var(--rl-panel);
  box-shadow: inset 3px 0 var(--rl-orange);
  color: var(--rl-link);
}
.channels b { display: flex; align-items: center; gap: 8px; }
.channels i { width: 7px; height: 7px; border: 1px solid var(--rl-strong-line); }
.channels .ready { border-color: var(--rl-ok); background: var(--rl-ok); }
.channels small { margin-left: 15px; font-size: 12px; }
form { display: grid; gap: 7px; align-content: start; padding: 18px 22px; }
h3 { display: flex; justify-content: space-between; align-items: center; gap: 8px; font-size: 18px; }
h3 span { color: var(--rl-warning); font-size: 13px; }
.source { color: var(--rl-link); font-size: 13px; padding-bottom: 12px; border-bottom: 1px solid var(--rl-line); }
fieldset { min-width: 0; padding: 0; border: 0; }
label { display: grid; grid-template-columns: minmax(0,1fr); gap: 4px; margin: 8px 0 5px; font-weight: 650; }
input, select {
  width: 100%;
  min-width: 0;
  padding: 7px 9px;
  border-radius: 1px;
  border: 1px solid var(--rl-strong-line);
  color: var(--rl-ink);
  background-color: var(--rl-raised);
  font-size: 14px;
  min-height: 38px;
  scroll-margin-block: 70px;
}
input {
  font-family: var(--rl-mono);
  --mark: linear-gradient(var(--rl-orange),var(--rl-orange));
  background-image: var(--mark),var(--mark),var(--mark),var(--mark);
  background-size: 6px 1px;
  background-position: top left, top right, bottom left, bottom right;
  background-repeat: no-repeat;
}
input::placeholder { color: var(--rl-muted); }
select:disabled { color: var(--rl-text); opacity: 1; background-color: var(--rl-bg); }
fieldset p, .notice { font-size: 13px; }
.hint { margin-top: 7px; }
.controls { display: flex; flex-wrap: wrap; justify-content: flex-end; align-items: center; gap: 8px; margin-top: 16px; }
.controls p { width: 100%; color: var(--rl-warning); }
.reset { margin-right: auto; }
.primary { color: var(--rl-panel); background: var(--rl-ink); font-weight: 700; }
button:not(:disabled):hover { outline: 1px solid var(--rl-orange); outline-offset: -1px; }
.ok { color: var(--rl-ok); }
.notice { display: flex; align-items: center; justify-content: space-between; gap: 10px; padding-top: 12px; }
.notice[role=alert], .field-error { color: var(--rl-error); }
.field-error { margin-top: 6px; }
.field-error button { padding: 2px 6px; }
.notice button { flex: none; }
@media (max-width: 710px) {
  .model-settings { padding: 0 12px 12px; }
  .workspace { display: block; }
  .channels { display: none; }
  .mobile-picker { display: grid; margin: 0; padding: 10px 12px; background: var(--rl-bg); }
  form { padding: 12px; }
  button { padding: 8px 10px; }
  input { font-size: 16px; }
}
</style>
