import { computed, onBeforeUnmount, ref, shallowRef } from 'vue'
import { closeVoiceContext, createVoiceContext, createVoiceSignal } from '../utils/voiceSignal.js'

export interface VoiceSignal {
  readonly status: 'live' | 'blocked' | 'muted' | 'unavailable' | 'ended'
  read(): { level: number; pitch: number; wave: Float32Array; bands: Float32Array }
  dispose(): void
}

const signalMessages = {
  live: '',
  blocked: '浏览器暂停了声音分析，录音仍在继续。请停止后重新点击录音。',
  muted: '麦克风没有输入，请检查设备是否静音或切换麦克风。',
  unavailable: '当前无法显示声音波形，录音仍在继续。',
  ended: '麦克风连接已中断，录音已停止。'
}

const recorderMessages = {
  unsupported: '录音需要 HTTPS 或 localhost，并使用支持麦克风的浏览器。你也可以上传录音。',
  interrupted: '录音被设备中断，请重录或上传音频。',
  tooShort: '录音太短，请完整读出题目。',
  denied: '麦克风权限未开启，请允许麦克风或上传已有音频。',
  noDevice: '未找到麦克风，请连接设备或上传已有音频。',
}

interface RecorderOptions {
  audioConstraints?: MediaTrackConstraints
  messages?: Partial<typeof recorderMessages>
}

type AcquireStream = (options: MediaStreamConstraints) => Promise<MediaStream>

export function usePronunciationRecorder(
  onRecording: (blob: Blob) => void,
  config: RecorderOptions | AcquireStream = {}
) {
  const options = typeof config === 'function' ? {} : config
  const acquire: AcquireStream = typeof config === 'function'
    ? config
    : constraints => navigator.mediaDevices.getUserMedia(constraints)
  const messages = { ...recorderMessages, ...options.messages }
  const state = ref<'idle' | 'requesting' | 'recording' | 'stopping'>('idle')
  const elapsed = ref(0)
  const level = ref(0)
  const pitch = ref(0)
  const signal = shallowRef<VoiceSignal | null>(null)
  const error = ref('')
  let ticket = 0
  let recorder: MediaRecorder | null = null
  let stream: MediaStream | null = null
  const recordingStream = computed(() => (state.value === 'recording' ? stream : null))
  let pendingContext: AudioContext | null = null
  let permissionTimer: ReturnType<typeof setTimeout> | undefined
  let timer: ReturnType<typeof setInterval> | undefined
  let started = 0
  let warning = ''
  let disposed = false

  function setWarning(message: string) {
    if (!error.value || error.value === warning) error.value = message
    warning = message
  }

  function release() {
    clearTimeout(permissionTimer)
    clearInterval(timer)
    signal.value?.dispose()
    signal.value = null
    closeVoiceContext(pendingContext)
    pendingContext = null
    stream?.getTracks().forEach((track) => {
      track.onended = null
      track.stop()
    })
    stream = null
    level.value = 0
    pitch.value = 0
    setWarning('')
  }

  function cancel() {
    ticket++
    const active = recorder
    recorder = null
    try {
      if (active && active.state !== 'inactive') active.stop()
    } catch {}
    release()
    state.value = 'idle'
  }

  function interrupted() {
    cancel()
    error.value = messages.interrupted
  }

  function stop() {
    if (state.value === 'requesting') return cancel()
    if (state.value !== 'recording' || !recorder) return
    const active = recorder
    state.value = 'stopping'
    elapsed.value = (performance.now() - started) / 1000
    try {
      if (active.state !== 'inactive') active.stop()
    } catch {
      interrupted()
      return
    }
    if (recorder === active) release()
  }

  async function start() {
    if (disposed || state.value !== 'idle') return
    error.value = ''
    if (
      !globalThis.isSecureContext ||
      !navigator.mediaDevices?.getUserMedia ||
      !globalThis.MediaRecorder
    ) {
      error.value = messages.unsupported
      return
    }
    state.value = 'requesting'
    const current = ++ticket
    permissionTimer = setTimeout(() => {
      if (current === ticket && state.value === 'requesting') {
        cancel()
        error.value = '尚未获得麦克风授权，请检查浏览器提示后再试。'
      }
    }, 20000)
    try {
      pendingContext = createVoiceContext()
      const acquired = await acquire({
        audio: {
          channelCount: { ideal: 1 },
          echoCancellation: { ideal: false },
          noiseSuppression: { ideal: false },
          autoGainControl: { ideal: false },
          ...options.audioConstraints
        }
      })
      if (disposed || current !== ticket) {
        acquired.getTracks().forEach((track) => track.stop())
        return
      }
      clearTimeout(permissionTimer)
      stream = acquired
      const tracks = acquired.getAudioTracks()
      if (!tracks.length || acquired.active === false || tracks.every(track => track.readyState === 'ended')) {
        interrupted()
        return
      }
      const mimeType = [
        'audio/webm;codecs=opus',
        'audio/mp4',
        'audio/ogg;codecs=opus',
        'audio/webm'
      ].find((type) => MediaRecorder.isTypeSupported?.(type))
      const active = new MediaRecorder(acquired, mimeType ? { mimeType } : undefined)
      recorder = active
      const chunks: Blob[] = []
      const isCurrent = () => current === ticket && recorder === active
      active.ondataavailable = (event) => {
        if (isCurrent() && event.data.size) chunks.push(event.data)
      }
      active.onerror = () => {
        if (isCurrent()) interrupted()
      }
      active.onstop = () => {
        if (!isCurrent()) return
        if (state.value === 'recording') elapsed.value = (performance.now() - started) / 1000
        recorder = null
        release()
        state.value = 'idle'
        const blob = new Blob(chunks, { type: active.mimeType })
        if (blob.size && elapsed.value >= 0.25) onRecording(blob)
        else error.value = messages.tooShort
      }
      function ended() {
        if (!isCurrent() || state.value !== 'recording') return
        error.value = signalMessages.ended
        stop()
      }
      tracks.forEach((track) => {
        track.onended = ended
      })
      const input = createVoiceSignal(acquired, pendingContext) as VoiceSignal
      pendingContext = null
      signal.value = input
      elapsed.value = 0
      started = performance.now()
      active.start(200)
      if (!isCurrent()) return
      state.value = 'recording'
      timer = setInterval(() => {
        if (!isCurrent() || state.value !== 'recording') return
        elapsed.value = (performance.now() - started) / 1000
        const frame = input.read()
        level.value = frame.level
        pitch.value = frame.pitch
        const status = input.status
        if (status === 'ended') return ended()
        setWarning(signalMessages[status])
        if (elapsed.value >= 30) stop()
      }, 40)
    } catch (caught) {
      if (current !== ticket || disposed) return
      cancel()
      const name = caught instanceof DOMException ? caught.name : ''
      error.value =
        name === 'NotAllowedError'
          ? messages.denied
          : name === 'NotFoundError'
            ? messages.noDevice
            : '无法开始录音，请检查设备后重试。'
    }
  }

  onBeforeUnmount(() => {
    disposed = true
    cancel()
  })
  return { state, elapsed, level, pitch, stream: recordingStream, signal, error, start, stop, cancel }
}
