// 语音端点客户端. Vite dev server 会把 /api/* 代理到 cet-agent 后端 (127.0.0.1:8000).
// 后端定义: backend/api/speech.py (ASR: qwen-audio-3.0-asr-flash, TTS: qwen-audio-3.0-tts-plus)

export interface AsrResult {
  transcript: string
  no_speech?: boolean
  request_id?: string
  audio_bytes?: number
  format?: string
  usage?: Record<string, unknown>
}

/** 上传一段音频 blob (MediaRecorder 出来的 webm/opus 优先), 拿回转写文本 */
export async function transcribe(audio: Blob, signal?: AbortSignal): Promise<AsrResult> {
  const form = new FormData()
  // MediaRecorder 出来的 blob 有 type 属性 (audio/webm;codecs=opus); FastAPI 会读 UploadFile.content_type
  form.append('audio', audio, `speech.${(audio.type.split('/')[1] ?? 'webm').split(';')[0]}`)
  const r = await fetch('/api/speech/asr', { method: 'POST', body: form, signal })
  if (!r.ok) throw new Error(`ASR ${r.status}: ${await r.text()}`)
  return r.json() as Promise<AsrResult>
}

/** 合成语音, 返回可 decode 的 mp3 ArrayBuffer (直接喂 viewer.speak) */
export async function synthesize(text: string, voice?: string, signal?: AbortSignal): Promise<ArrayBuffer> {
  const r = await fetch('/api/speech/tts', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(voice ? { text, voice } : { text }),
    signal,
  })
  if (!r.ok) throw new Error(`TTS ${r.status}: ${await r.text()}`)
  return r.arrayBuffer()
}
