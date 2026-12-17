<script setup lang="ts">
import { nextTick, ref } from 'vue'
import type { SpeakingPartner } from '@/api/speaking'
import { readLocalModel, type LocalModel } from '@/live2d/localModel'

const props = defineProps<{
  selected: SpeakingPartner
  name: string
  localName?: string
  busy: boolean
  playing: boolean
  ready: boolean
}>()
const emit = defineEmits<{
  choose: [id: SpeakingPartner]
  import: [model: LocalModel]
  preview: []
}>()
const base = import.meta.env.BASE_URL
const options = [
  { id: 'luna', name: '露娜', tag: 'Luna', description: '耐心倾听，温柔纠音' },
  { id: 'taffy', name: '塔菲', tag: 'Taffy', description: '校园电台，轻快畅聊' },
  { id: 'nailong', name: '奶龙', tag: 'Nailong', description: '幽默活泼，轻松开口' },
  { id: 'expressions', name: '晓艳老师', tag: 'Xiaoyan', description: '六连表情，点击听原声' },
] as const
const open = ref(false)
const trigger = ref<HTMLButtonElement>()
const input = ref<HTMLInputElement>()
const loading = ref(false)
const error = ref('')
let pending = 0
function close() {
  open.value = false
  error.value = ''
  loading.value = false
  pending++
  void nextTick(() => trigger.value?.focus({ preventScroll: true }))
}
function choose(id: SpeakingPartner) {
  if (props.busy) return
  emit('choose', id)
  close()
}
async function importFolder(event: Event) {
  const field = event.target as HTMLInputElement
  const files = Array.from(field.files || [])
  field.value = ''
  if (!files.length || !open.value || props.busy) return
  error.value = ''
  loading.value = true
  const token = ++pending
  try {
    const source = await readLocalModel(files)
    if (token !== pending || props.busy) return
    emit('import', source)
    close()
  } catch (e) {
    if (token === pending) error.value = (e as Error).message
  } finally {
    if (token === pending) loading.value = false
  }
}
</script>

<template>
  <section class="partners" aria-label="口语搭档" @keydown.esc="close"
    :style="{
      '--portrait-luna': 'url(' + base + 'models/jellyfish/ICON.png)',
      '--portrait-taffy': 'url(' + base + 'models/taffy/portrait.png)',
      '--portrait-nailong': 'url(' + base + 'models/nailong/full-hd.png)',
      '--portrait-expressions': 'url(' + base + 'models/expressions/1.jpg)',
    }">
    <div v-if="open" class="shade" @click="close" />
    <div class="tools">
      <button type="button" ref="trigger" class="current" aria-label="切换角色"
        :aria-expanded="open" :disabled="busy" @click="open ? close() : open = true">
        <i :class="['portrait', selected]" aria-hidden="true">{{ selected === 'local' ? name.slice(0, 1) : '' }}</i>
        <span class="who"><b>{{ name }}</b><small>切换角色</small></span>
        <svg viewBox="0 0 20 20" aria-hidden="true" :class="{ flipped: open }"><path d="m5 8 5 5 5-5"/></svg>
      </button>
      <button class="preview" type="button" :disabled="!ready || busy" :aria-pressed="playing"
        :title="!ready ? '角色准备中' : playing ? '停止试听' : '试听英语对话音色，不使用麦克风'" @click="emit('preview')">
        <svg v-if="playing" viewBox="0 0 20 20" fill="currentColor"><rect x="5" y="5" width="10" height="10" rx="1"/></svg>
        <svg v-else viewBox="0 0 20 20"><path d="M2 8h3l4-4v12l-4-4H2zM12.5 7a4.4 4.4 0 0 1 0 6M15 4a8 8 0 0 1 0 12"/></svg>
        {{ playing ? '停止' : '试听' }}
      </button>
    </div>
    <div v-if="open" class="choices" role="group" aria-label="选择口语搭档">
      <header>选择口语搭档<button aria-label="关闭角色选择" type="button" @click="close"><svg viewBox="0 0 20 20"><path d="m5 5 10 10M5 15 15 5"/></svg></button></header>
      <button v-for="item in options" :key="item.id" type="button" class="choice" :data-character="item.id"
        :aria-pressed="selected === item.id" @click="choose(item.id)">
        <i class="portrait" :class="item.id" aria-hidden="true" />
        <span><b>{{ item.name }} <em>{{ item.tag }}</em></b><small>{{ item.description }}</small></span>
        <svg v-if="selected === item.id" class="check" viewBox="0 0 20 20"><path d="m4.5 10 4 4 7-8"/></svg>
      </button>
      <button v-if="localName" type="button" class="choice" :aria-pressed="selected === 'local'" @click="choose('local')">
        <i class="portrait local" aria-hidden="true">{{ localName.slice(0, 1) }}</i>
        <span><b>{{ localName }}</b><small>本地 Live2D 角色</small></span>
        <svg v-if="selected === 'local'" class="check" viewBox="0 0 20 20"><path d="m4.5 10 4 4 7-8"/></svg>
      </button>
      <input ref="input" type="file" webkitdirectory multiple hidden @change="importFolder" />
      <button type="button" class="import" :disabled="loading" @click="input?.click()">
        <svg viewBox="0 0 20 20"><path d="M10 4v12M4 10h12"/></svg>
        {{ loading ? '正在读取…' : localName ? '更换本地模型' : '导入 Live2D 模型' }}
      </button>
      <small class="info">选择含 .model3.json 的文件夹。仅本页使用，模型文件不会上传。</small>
      <small v-if="error" class="warning" role="alert">{{ error }}</small>
    </div>
  </section>
</template>

<style scoped>
.partners {
  /* Keep the controls legible when the stage has its own character palette. */
  --cet-brand: var(--rl-link);
  --cet-ink: var(--rl-ink);
  --cet-muted: var(--rl-muted);
  --cet-surface: var(--rl-panel);
  --cet-line: var(--rl-line);
  --sp-line: var(--rl-strong-line);
  position:absolute; left:24px; top:24px; z-index:4; color:var(--cet-ink);
}
.partners:has(.choices){z-index:10}
.tools,.choices {
  position:relative; background:var(--cet-surface,#fff); box-shadow:none;
  border:1px solid var(--sp-line); border-radius:2px; padding:5px;
}
.tools,.current,.preview,.choice,header,.import {display:flex;align-items:center;gap:10px}
.partners button {font:inherit; border:0; color:inherit; background:none; cursor:pointer; text-align:left}
.partners button:disabled {opacity:.6}
.partners button:hover:not(:disabled){color:var(--cet-brand)}
.tools {height:56px; box-sizing:border-box; gap:7px}
svg {width:18px;height:18px;flex-shrink:0;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linejoin:round;stroke-linecap:round;vertical-align:middle}
.flipped{transform:rotate(180deg)}
.current {padding:0 3px;gap:8px}
.portrait {display:grid;place-items:center;width:40px;height:40px;border-radius:50%;overflow:hidden;font-style:normal;flex-shrink:0;box-shadow:inset 0 0 0 1px #5238620d}
.portrait.luna{background:#e2ecff var(--portrait-luna) center/cover no-repeat}
.portrait.taffy{background:#ffe6ef var(--portrait-taffy) 7.7% 47%/255% auto no-repeat}
.portrait.nailong {background:var(--rl-bg);box-shadow:inset 0 0 0 1px var(--rl-line)}
.portrait.nailong::before {
  content: ""; width:100%; height:100%;
  background:var(--portrait-nailong) 41% 4%/295% auto no-repeat;
  filter:var(--nailong-matte);
}
.portrait.expressions{background:#10141c var(--portrait-expressions) 50% 46%/135% auto no-repeat}
.portrait.local{background:#e3f4ed;color:#276a71}
.current b,.choice b,small{display:block;line-height:1.4;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.current b{max-width:96px;font-size:15px}
small{font-size:12px;color:var(--cet-muted)}
.partners .preview{gap:5px;font-size:14px;color:var(--cet-brand);background:color-mix(in srgb,var(--cet-brand) 8%,transparent);padding:10px;border-radius:2px}
.preview[aria-pressed=true] svg{fill:currentColor}
.shade {position:fixed;inset:0;background:#1222301f}
.choices {width:min(310px,calc(100vw - 36px));box-sizing:border-box;position:absolute;top:calc(100% + 10px);left:0;padding:14px;max-height:calc(100dvh - var(--cet-nav-h) - 115px);overflow:auto}
header {justify-content:space-between; font-weight:600;padding:0 0 10px 4px}
header button {padding:4px}
.choice span{min-width:0}
.choice em{font-size:13px;margin-left:5px;font-weight:500;color:var(--cet-muted)}
.choice .portrait {width:51px;height:51px}
.partners .choice {padding:10px;width:100%;border:1px solid transparent;border-radius:2px;gap:12px}
.choice small{font-size:13px;margin-top:3px}
.partners .choice[aria-pressed=true]{box-shadow:inset 3px 0 var(--rl-orange);color:var(--cet-brand);border-color:color-mix(in srgb,var(--cet-brand) 26%, transparent);background:color-mix(in srgb,var(--cet-brand) 6%,transparent)}
.check{margin-left:auto;background:var(--cet-brand);stroke:var(--rl-panel);border-radius:50%;width:20px;height:20px}
.partners .import{font-size:14px;color:var(--cet-brand);font-weight:500;padding:12px 5px 7px;width:100%;border-top:1px solid var(--cet-line);margin-top:6px}
.info,.warning{white-space:normal;line-height:1.6;margin:0 6px}
.warning{color:var(--rl-error); margin-top:8px}
@media(max-width:860px){
  .partners{left:16px;top:auto;bottom:24px}
  .choices{top:auto;bottom:calc(100% + 10px);max-height:calc(100dvh - var(--cet-nav-h) - 100px)}
}
@media(max-width:600px){
  .partners{bottom:16px;left:10px}
  .tools{padding:4px;gap:1px}
  .current{gap:4px}
  .partners .preview{padding:9px 6px;font-size:13px;gap:3px}
  .portrait{width:34px;height:34px}
  .current b{max-width:56px;font-size:14px}
  .current small{font-size:11px}
  .current svg{width:14px}
}
@media(max-width:360px){ .current .who{display:none} }
</style>
