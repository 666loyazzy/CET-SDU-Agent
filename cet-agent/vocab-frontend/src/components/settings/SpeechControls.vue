<script setup lang="ts">
import { computed, ref } from 'vue'
import type { SpeechOptions } from '@/api/modelSettings'

const props = defineProps<{ edge: boolean, previewState: string }>()
const emit = defineEmits<{ preview: [role: string] }>()
const voice = defineModel<string>('voice')
const options = defineModel<SpeechOptions>('options', { required: true })
const sample = ref('speaking')
const voices = computed(() => props.edge
  ? ['en-US-JennyNeural', 'en-US-GuyNeural', 'en-US-AriaNeural', 'en-GB-SoniaNeural', 'en-GB-RyanNeural']
  : ['Portuguese_SmartYoungGirl', 'English_intellect_female_1', 'English_Resonant_Man',
    'English_radiant_girl', 'Indonesian_casual_reporter_vv2'])
const speeds = [
  ['cet4_speed', '四级正文'], ['cet6_speed', '六级正文'], ['narrator_speed', '题目旁白']
] as const
const samples = [
  ['speaking', '口语对话'], ['cet4_female', '四级女声'], ['cet4_male', '四级男声'],
  ['cet6_female', '六级女声'], ['cet6_male', '六级男声'], ['narrator', '题目旁白']
]
</script>

<template>
  <section class="speech-controls">
    <datalist id="cet-tts-voices">
      <option v-for="name in voices" :key="name" :value="name" />
    </datalist>
    <details class="dev-reference">
      <summary>注 · 开发阶段使用 MiniMax <code>speech-2.8-turbo</code>，查看参数</summary>
      <p>以下为开发时的参考值，展开不会修改当前设置。{{ edge ? 'Edge 使用独立音色，如需复现请先切换到 MiniMax。' : '请使用自己的 MiniMax API Key。' }}</p>
      <dl>
        <dt>基础 URL</dt><dd><code>https://api.minimaxi.chat/v1</code></dd>
        <dt>口语对话（露娜）</dt><dd><code>Portuguese_SmartYoungGirl</code> · 1.0×</dd>
        <dt>正文女声</dt><dd><code>English_intellect_female_1</code></dd>
        <dt>正文男声</dt><dd><code>English_Resonant_Man</code></dd>
        <dt>六级备用男声</dt><dd><code>Indonesian_casual_reporter_vv2</code></dd>
        <dt>正文语速</dt><dd>四级 1.0× · 六级 1.25×（含备用男声）</dd>
        <dt>题目旁白与选项</dt><dd><code>English_radiant_girl</code> · 1.0×</dd>
      </dl>
      <p>六级男声按篇切换。奶龙、塔菲和晓艳老师使用独立角色预设，具体参数见 README。</p>
      <p>程序自动设置 MiniMax T2A v2 请求参数。默认音量 1、音调 0，MP3 单声道，32 kHz、128 kbps，自动识别语言，非流式返回 Hex 音频。</p>
    </details>
    <p>可选择推荐音色或填写音色 ID。语速范围为 0.5 至 2 倍。</p>
    <fieldset>
      <legend>口语对话</legend>
      <div class="pair">
        <label>口语音色
          <input v-model.trim="voice" required spellcheck="false" list="cet-tts-voices" maxlength="128">
        </label>
        <label>口语语速
          <span><input v-model.number="options.speaking_speed" type="number" required min="0.5" max="2" step="0.01"></span>
        </label>
      </div>
    </fieldset>
    <fieldset>
      <legend>听力训练</legend>
      <div class="voices">
        <label>正文女声
          <input v-model.trim="options.listening_female" required spellcheck="false" list="cet-tts-voices" maxlength="128">
        </label>
        <label>正文男声
          <input v-model.trim="options.listening_male" required spellcheck="false" list="cet-tts-voices" maxlength="128">
        </label>
        <label>旁白音色
          <input v-model.trim="options.narrator" required spellcheck="false" list="cet-tts-voices" maxlength="128">
        </label>
        <label v-if="!edge">六级备用男声（选填）
          <input v-model.trim="options.cet6_alt_male" placeholder="留空只用正文男声" spellcheck="false" list="cet-tts-voices" maxlength="128"
            @input="sample === 'cet6_alt' && (sample = 'cet6_male')">
        </label>
      </div>
      <div class="rates">
        <label v-for="[field, name] in speeds" :key="field">{{ name }}语速
          <span><input v-model.number="options[field]" type="number" required min="0.5" max="2" step="0.01"></span>
        </label>
      </div>
      <p>新合成的音频使用以上设置。已有 AI 听力请点「重新生成音频」。真题原声不变。</p>
    </fieldset>
    <div class="preview">
      <select v-model="sample" aria-label="试听角色">
        <option v-for="[id, name] in samples" :key="id" :value="id">{{ name }}</option>
        <option v-if="options.cet6_alt_male" value="cet6_alt">六级备用男声</option>
      </select>
      <button type="button" @click="emit('preview', sample)">
        {{ previewState === 'loading' ? '取消试听' : previewState ? '停止试听' : '试听音色' }}
      </button>
    </div>
    <p>试听使用当前参数朗读固定英文短句，不会保存设置。{{ edge ? '' : 'MiniMax 可能产生费用。' }}</p>
  </section>
</template>

<style scoped>
.dev-reference { margin: 10px 0; border: 1px solid var(--rl-line); border-left: 3px solid var(--rl-orange); padding: 0 12px; overflow-wrap: anywhere; }
.dev-reference[open] { padding-bottom: 12px; }
summary { cursor: pointer; color: var(--rl-link); padding: 10px 0; font-weight: 700; line-height: 1.55; }
summary:focus-visible { outline: 2px solid var(--rl-orange); outline-offset: 2px; }
code { font: 600 12px/1.6 ui-monospace, Consolas, monospace; user-select: text; }
dl { display: grid; grid-template-columns: max-content minmax(0, 1fr); gap: 6px 16px; margin: 10px 0; padding-block: 10px; border-block: 1px solid var(--rl-line); }
dt { color: var(--rl-muted); }
dd { margin: 0; }
@media (max-width: 620px) {
  dl { grid-template-columns: 1fr; gap: 2px; }
  dt:not(:first-child) { margin-top: 6px; }
}

.speech-controls { font-size: 13px; }
.speech-controls * { box-sizing: border-box; min-width: 0; }
p { color: var(--rl-muted); margin: 6px 0 0; line-height: 1.5; }
fieldset { border: 0; border-top: 1px solid var(--rl-line); padding: 0; margin: 14px 0 0; }
legend { padding: 0 10px 0 0; font-size: 15px; font-weight: 750; color: var(--rl-link); }
.pair, .voices, .rates, .preview { display: grid; gap: 8px 12px; margin-top: 8px; }
.pair { grid-template-columns: 2fr 1fr; }
.voices { grid-template-columns: 1fr 1fr; }
.rates { grid-template-columns: repeat(3, 1fr); }
.preview { grid-template-columns: 1fr auto; margin-top: 14px; }
label { display: grid; align-content: end; gap: 4px; font-weight: 650; }
input, select, button {
  border: 1px solid var(--rl-strong-line); border-radius: 1px; color: var(--rl-ink);
  background: var(--rl-raised); min-height: 36px; padding: 6px 8px; width: 100%; font-size: 14px;
}
input { font-family: var(--rl-mono); }
span { display: grid; position: relative; }
span input { padding-right: 20px; }
span { color: var(--rl-muted); font-size: 0; }
span::after { content: '×'; position: absolute; right: 7px; top: 8px; font-size: 14px; }
button { color: var(--rl-link); border-color: currentColor; font-weight: 650; padding: 6px 16px; cursor: pointer; }
button:hover, input:hover, select:hover { border-color: var(--rl-orange); }
@media (max-width: 540px) {
  .pair, .voices { grid-template-columns: 1fr; }
  .rates { grid-template-columns: repeat(auto-fit, minmax(104px, 1fr)); }
  input, select { font-size: 16px; }
}
</style>
