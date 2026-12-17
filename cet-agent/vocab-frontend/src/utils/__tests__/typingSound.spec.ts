import { afterEach, expect, it, vi } from 'vitest'
import { createTypingSound } from '../typingSound'

function fakeAudioContext(state: AudioContextState = 'running') {
  const source = () => ({ buffer: null as AudioBuffer | null, connect: vi.fn(), disconnect: vi.fn(), start: vi.fn(), stop: vi.fn(), onended: null })
  const context = {
    state,
    sampleRate: 24000,
    currentTime: 5,
    destination: {},
    resume: vi.fn(async () => {}),
    close: vi.fn(async () => {}),
    createBuffer: vi.fn((_channels: number, length: number, _sampleRate: number) => {
      const samples = new Float32Array(length)
      return { getChannelData: () => samples }
    }),
    createBufferSource: vi.fn(source),
    createGain: vi.fn(() => ({
      gain: { setValueAtTime: vi.fn(), linearRampToValueAtTime: vi.fn() },
      connect: vi.fn(),
      disconnect: vi.fn(),
    })),
  }
  const audioContext = vi.fn(function () { return context })
  vi.stubGlobal('AudioContext', audioContext)
  return { context, audioContext }
}

afterEach(() => { vi.unstubAllGlobals() })

it('renders three distinct cues on demand and reuses the audio buffers', async () => {
  const { context, audioContext } = fakeAudioContext()
  const sound = createTypingSound()
  expect(audioContext).not.toHaveBeenCalled()

  await sound.play('correct')
  await sound.play('wrong')
  await sound.play('complete')
  await sound.play('correct')

  expect(audioContext).toHaveBeenCalledOnce()
  expect(context.createBuffer).toHaveBeenCalledTimes(3)
  const [correct, wrong, complete] = context.createBuffer.mock.results.map<Float32Array>(result => result.value.getChannelData())
  expect(correct.length).toBeLessThan(wrong.length)
  expect(wrong.length).toBeLessThan(complete.length)
  expect(complete.some(sample => Math.abs(sample) > .05)).toBe(true)
  const sources = context.createBufferSource.mock.results.map(result => result.value)
  expect(sources[0].buffer).toBe(sources[3].buffer)
  expect(sources[0].stop).toHaveBeenCalledOnce()
  expect(sources[3].start).toHaveBeenCalledOnce()
  sound.dispose()
  expect(sources[3].stop).toHaveBeenCalledOnce()
  expect(context.close).toHaveBeenCalledOnce()
})

it('suppresses stale sounds while resuming and cancels a pending cue on mute', async () => {
  const { context } = fakeAudioContext('suspended')
  let resume!: () => void
  const resuming = new Promise<void>(resolve => { resume = resolve })
  context.resume.mockReturnValue(resuming)
  const sound = createTypingSound()
  const first = sound.play('correct')
  const last = sound.play('wrong')
  context.state = 'running'
  resume()
  await Promise.all([first, last])
  expect(context.createBufferSource).toHaveBeenCalledOnce()
  expect(context.createBuffer).toHaveBeenCalledWith(1, 4128, 24000)

  context.state = 'suspended'
  const muted = sound.play('complete')
  sound.stop()
  context.state = 'running'
  await muted
  expect(context.createBufferSource).toHaveBeenCalledOnce()
  sound.dispose()
})
