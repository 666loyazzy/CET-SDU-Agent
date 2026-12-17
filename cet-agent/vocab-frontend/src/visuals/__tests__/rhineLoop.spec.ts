import { describe, expect, it } from 'vitest'
import { cycleMs, loopPose } from '../rhineLoop'

describe('Pioneer ribbon motion', () => {
  it('rolls once, flattens and opens again without a visible jump at the seam', () => {
    const start = loopPose(0)
    const finish = loopPose(cycleMs - .001)
    expect(start.flat).toBe(0)
    expect(loopPose(.17 * cycleMs).roll).toBeCloseTo(Math.PI)
    expect(loopPose(.36 * cycleMs).flat).toBeGreaterThan(0)
    expect(loopPose(.36 * cycleMs).flat).toBeLessThan(1)
    expect(loopPose(.5 * cycleMs).flat).toBe(1)
    expect(finish.flat).toBeCloseTo(start.flat, 6)
    expect(finish.roll - start.roll).toBeCloseTo(Math.PI * 2)
    expect(loopPose(cycleMs)).toEqual(start)
  })

  it('opens the gap only on the flat path and keeps the signs inside their reveal window', () => {
    const middle = loopPose(.6 * cycleMs)
    expect(middle.gap).toBeGreaterThan(0)
    expect(middle.plus).toBe(1)
    expect(middle.minus).toBe(1)
    expect(middle.caption).toBe(1)
    expect(loopPose(.7 * cycleMs).offset).toBeGreaterThan(middle.offset)
    for (let elapsed = 0; elapsed < cycleMs; elapsed += 30) {
      const pose = loopPose(elapsed)
      if (pose.flat !== 1) expect(pose.gap).toBe(0)
      if (!pose.flat) expect(pose.plus + pose.minus + pose.caption).toBe(0)
    }
  })
})
