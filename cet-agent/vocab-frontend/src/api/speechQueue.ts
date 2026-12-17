// 句级 TTS 队列播放器: LLM 流式吐字 → 按 . ! ? 切句 → 每句 parallel synthesize → 顺序 speak
//
// 用法:
//   const q = createSentenceSpeaker(buf => viewer.speak(buf))
//   q.push(chunk)  // 每次 SSE text 事件调
//   q.end()        // 流结束 (done 事件) 时调, flush 尾巴
//   await q.waitDone()  // 想等所有音频播完再回 idle
//
// 关键设计: TTS 请求在拿到完整句子的瞬间就发出去 (audioQueue 存 Promise), 与
// 后续 LLM 输出、以及前面音频的播放完全并发. speak 环节保持严格顺序播放.

import { synthesize } from './speech'

type SpeakFn = (buf: ArrayBuffer) => Promise<void>

// 句尾: . ! ? 加可选闭合标点 + 后续空白 (或换行). 只匹配 "已完成" 的句子,
// 尾巴留在 buffer 里等下轮 chunk. 使用 g flag 循环扫.
const SENTENCE_RE = /[^.!?\n]*[.!?]+["')\]]*(?=\s|\n)/g

export interface SentenceSpeaker {
  push: (chunk: string) => void
  end: () => void
  waitDone: () => Promise<void>
  cancel: () => void
}

export function createSentenceSpeaker(speakFn: SpeakFn, voice?: string, signal?: AbortSignal): SentenceSpeaker {
  let buffer = ''
  const audioQueue: Array<Promise<ArrayBuffer | null>> = []
  let playbackError: unknown
  let playing = false
  let finished = false
  let cancelled = false
  let resolveDone!: () => void
  const donePromise = new Promise<void>((r) => (resolveDone = r))

  function maybeResolve() {
    if (finished && audioQueue.length === 0 && !playing) resolveDone()
  }

  async function playLoop() {
    if (playing) return
    playing = true
    while (audioQueue.length > 0 && !cancelled) {
      const p = audioQueue.shift()!
      try {
        const buf = await p
        if (cancelled) break
        if (buf) await speakFn(buf)
      } catch (e) {
        playbackError = e
      }
    }
    playing = false
    maybeResolve()
  }

  function enqueueSentence(raw: string) {
    const s = raw.trim()
    if (!s) return
    // 立即发 TTS, 不 await; 把 Promise 塞进队列, 播放循环轮到它时才 await
    const p = synthesize(s, voice, signal).catch((e) => {
      playbackError = e
      return null
    })
    audioQueue.push(p)
    void playLoop()
  }

  function push(chunk: string) {
    if (cancelled) return
    buffer += chunk
    let lastIdx = 0
    SENTENCE_RE.lastIndex = 0
    let m: RegExpExecArray | null
    while ((m = SENTENCE_RE.exec(buffer)) !== null) {
      const endIdx = SENTENCE_RE.lastIndex
      enqueueSentence(buffer.slice(lastIdx, endIdx))
      lastIdx = endIdx
    }
    if (lastIdx > 0) buffer = buffer.slice(lastIdx)
  }

  function end() {
    if (finished || cancelled) return
    // Flush 尾巴: 即使没有句末标点也当最后一句发出去 (常见于 "I'm fine" 无句号)
    if (buffer.trim()) enqueueSentence(buffer)
    buffer = ''
    finished = true
    maybeResolve()
  }

  function cancel() {
    cancelled = true
    audioQueue.length = 0
    buffer = ''
    finished = true
    resolveDone()
  }

  return { push, end, waitDone: async () => {
    await donePromise
    if (!cancelled && playbackError) throw playbackError
  }, cancel }
}
