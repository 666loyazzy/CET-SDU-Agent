// 直接搬 vrm-demo 的 lipSync (VirtualWife 移植版), 无框架依赖
// 输出的 volume 数字直接喂 Live2D 的 ParamMouthOpenY (0-1 范围)

const TIME_DOMAIN_DATA_LENGTH = 2048

export interface LipSyncAnalyzeResult {
  volume: number
}

export class LipSync {
  private active?: AudioBufferSourceNode
  private revision = 0
  public readonly audio: AudioContext
  public readonly analyser: AnalyserNode
  public readonly timeDomainData: Float32Array
  public previousValue: number

  constructor(audio: AudioContext) {
    this.audio = audio
    this.previousValue = 0
    this.analyser = audio.createAnalyser()
    this.timeDomainData = new Float32Array(TIME_DOMAIN_DATA_LENGTH)
  }

  public update(): LipSyncAnalyzeResult {
    this.analyser.getFloatTimeDomainData(this.timeDomainData)
    let volume = 0.0
    for (let i = 0; i < TIME_DOMAIN_DATA_LENGTH; i++) {
      volume = Math.max(volume, Math.abs(this.timeDomainData[i]))
    }
    const randomFactor = Math.random() * 0.1 + 0.95
    volume = 1 / (1 + Math.exp(-45 * volume * randomFactor + 5))
    if (volume < 0.1) volume = 0
    else if (volume > 0.9) volume = 1
    const eased = this.easeValue(volume, 0.3) * 3
    return { volume: eased }
  }

  private easeValue(target: number, easingFactor: number): number {
    const eased = (target - this.previousValue) * easingFactor + this.previousValue
    this.previousValue = eased
    return eased
  }

  public async playFromArrayBuffer(
    buffer: ArrayBuffer,
    onEnded?: () => void,
  ): Promise<AudioBufferSourceNode | undefined> {
    // 关键: bufferSource.start() 是非阻塞的, 早期版本 await decode 后就 return —
    // 结果 caller 以为播完了, 实际才刚开始, 多句 TTS 会重叠. 现在改成等 'ended'.
    this.stop()
    const revision = this.revision
    const audioBuffer = await this.audio.decodeAudioData(buffer)
    if (revision !== this.revision || this.audio.state === 'closed') return
    const bufferSource = this.audio.createBufferSource()
    this.active = bufferSource
    bufferSource.buffer = audioBuffer
    bufferSource.connect(this.audio.destination)
    bufferSource.connect(this.analyser)
    const done = new Promise<void>((resolve) => {
      bufferSource.addEventListener('ended', () => {
        bufferSource.disconnect()
        if (this.active === bufferSource) {
          this.active = undefined
          onEnded?.()
        }
        resolve()
      })
    })
    bufferSource.start()
    await done
    return bufferSource
  }

  public stop() {
    this.revision++
    this.active?.stop()
    this.active = undefined
    this.previousValue = 0
  }

  public connectMediaStream(stream: MediaStream): MediaStreamAudioSourceNode {
    const source = this.audio.createMediaStreamSource(stream)
    source.connect(this.analyser)
    return source
  }
}
