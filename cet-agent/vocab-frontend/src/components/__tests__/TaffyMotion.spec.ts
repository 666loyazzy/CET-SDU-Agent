import { describe, expect, it } from 'vitest'
import { TaffyMotion } from '@/components/speaking/taffyMotion'

function actor(animated = true) {
  const motion = new TaffyMotion()
  let time = 0
  function advance(ms: number, analyser?: AnalyserNode) {
    for (let i = 0; i < ms; i += 10) {
      time += 10
      motion.update(time, .01, animated, analyser)
    }
    return { ...motion.pose }
  }
  return { motion, advance }
}

// 48 kHz / 1024 samples gives ~47 Hz per bin. No browser audio device needed.
function voice(amplitude: number, bin = 10) {
  return {
    context: { sampleRate: 48000 },
    fftSize: 1024,
    getFloatTimeDomainData(wave: Float32Array) { wave.fill(amplitude) },
    getByteFrequencyData(spectrum: Uint8Array) {
      spectrum.fill(0)
      spectrum[bin] = 210
    },
  } as unknown as AnalyserNode
}

describe('TaffyMotion', () => {
  it('greets with a wink, defers the imminent blink and lets her smile fade', () => {
    const { motion, advance } = actor()
    advance(2300)
    motion.greet()
    const greeting = advance(200)
    expect(greeting.wink).toBeGreaterThan(.9)
    expect(greeting.blink).toBe(0)
    expect(greeting.smile).toBeGreaterThan(.5)
    expect(advance(300)).toMatchObject({ wink: 0, blink: 0, smile: 1 })
    expect(advance(4100).smile).toBe(0)
  })

  it('closes and reopens both eyes when idle, respecting reduced motion', () => {
    const { advance } = actor()
    expect(advance(2300).blink).toBe(0)
    expect(advance(200)).toMatchObject({ blink: 1, wink: 0 })
    expect(advance(200).blink).toBe(0)
    const quiet = actor(false)
    const still = quiet.advance(2500)
    expect(still).toMatchObject({ blink: 0, sway: 0 })
    expect(still.breath).toBeCloseTo(0, 4)
    quiet.motion.greet()
    expect(quiet.advance(200).wink).toBe(0)
  })

  it('attends to the learner and glances up while thinking', () => {
    const { motion, advance } = actor()
    motion.greet()
    advance(100)
    motion.setState('listening')
    expect(advance(20)).toMatchObject({ wink: 0, smile: 0 })
    const attentive = advance(850)
    expect(attentive.lean).toBeGreaterThan(.9)
    expect(attentive.gazeY).toBeGreaterThan(0)
    motion.setState('thinking')
    const thinking = advance(850)
    expect(thinking.lean).toBeLessThan(.1)
    expect(thinking.gazeX).toBeGreaterThan(.5)
    expect(thinking.gazeY).toBeLessThan(-.4)
  })

  it('follows audio only while speaking, suppresses noise and eases the mouth shut', () => {
    const { motion, advance } = actor()
    const loud = voice(.25)
    motion.setState('listening')
    expect(advance(100, loud).mouth).toBe(0)
    motion.setState('speaking')
    expect(advance(100, voice(.004)).mouth).toBe(0)
    const soft = advance(120, voice(.06))
    expect(soft.mouth).toBeGreaterThan(.1)
    const open = advance(120, loud)
    expect(open.mouth).toBeGreaterThan(soft.mouth)
    expect(open.mouth).toBeLessThanOrEqual(1)
    motion.setState('idle')
    const closing = advance(20, loud)
    expect(closing.mouth).toBeGreaterThan(0)
    expect(closing.mouth).toBeLessThan(open.mouth)
    expect(advance(400).mouth).toBeLessThan(.01)
  })

  it('distinguishes spectral balance from loudness when shaping the lips', () => {
    const { motion, advance } = actor()
    motion.setState('speaking')
    const low = advance(300, voice(.08, 10))
    const high = advance(300, voice(.08, 50))
    expect(low.round).toBeGreaterThan(.9)
    expect(high.round).toBeLessThan(.1)
    expect(high.mouth).toBeCloseTo(low.mouth, 3)
  })
})
