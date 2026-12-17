export const pitchFloor = 70
export const pitchCeiling = 500

export function createLivePitch(sampleRate: number) {
  const stride = Math.max(1, Math.round(sampleRate / 10000))
  const rate = sampleRate / stride
  const size = Math.floor(rate * 0.04)
  const maxLag = Math.ceil(rate / pitchFloor) + 1
  const signal = new Float32Array(size)
  const difference = new Float32Array(maxLag + 1)
  const highPass = 1 - Math.exp((-2 * Math.PI * 65) / rate)
  const lowPass = 1 - Math.exp((-2 * Math.PI * 1300) / rate)
  let previous: number | null = null

  function fundamental(length: number) {
    const count = length - maxLag
    if (count < maxLag) return null
    const start = Math.min(Math.round(rate * 0.008), count - maxLag)
    let total = 0
    let last = 1
    for (let lag = 1; lag <= maxLag; lag++) {
      let sum = 0
      for (let i = start; i < count; i++) {
        const delta = signal[i] - signal[i + lag]
        sum += delta * delta
      }
      difference[lag] = sum
      total += sum
      const normalized = total > 0 ? (sum * lag) / total : 1
      if (last < 0.18 && normalized >= last) {
        const center = difference[lag - 1]
        const left = difference[lag - 2]
        const curvature = left + sum - 2 * center
        const offset = curvature > 0 ? (left - sum) / (2 * curvature) : 0
        const hz = rate / (lag - 1 + Math.min(0.5, Math.max(-0.5, offset)))
        return hz >= pitchFloor && hz <= pitchCeiling ? hz : null
      }
      last = normalized
    }
    return null
  }

  return (samples: Float32Array) => {
    const length = Math.min(size, Math.floor(samples.length / stride))
    let index = samples.length - length * stride
    let baseline = samples[index]
    let filtered = 0
    let sum = 0
    let power = 0
    let voicePower = 0
    for (let i = 0; i < length; i++) {
      let block = 0
      for (let j = 0; j < stride; j++) {
        const value = samples[index++]
        block += value
        power += value * value
      }
      sum += block
      const input = block / stride
      baseline += highPass * (input - baseline)
      filtered += lowPass * (input - baseline - filtered)
      signal[i] = filtered
      voicePower += filtered * filtered
    }
    const n = length * stride
    const rms = Math.sqrt(Math.max(0, power / n - (sum / n) ** 2))
    const level = rms > 0.004 ? Math.min(1, Math.log1p(30 * rms) / Math.log(31)) : 0
    const hz = level && voicePower > length * 0.003 ** 2 ? fundamental(length) : null
    if (hz !== null && previous !== null && Math.abs(Math.log2(hz / previous)) < 0.25) {
      previous += (hz - previous) * 0.65
    } else {
      previous = hz
    }
    return { level, pitchHz: previous }
  }
}
