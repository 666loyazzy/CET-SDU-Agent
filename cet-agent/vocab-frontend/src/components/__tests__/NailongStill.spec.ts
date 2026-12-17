import { enableAutoUnmount, flushPromises, mount } from '@vue/test-utils'
import { nextTick } from 'vue'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import NailongAvatar from '@/components/speaking/NailongAvatar.vue'

const motionAllowed = await vi.hoisted(async () => (await import('vue')).ref(true))
vi.mock('@/composables/studyMotion', () => ({ motionAllowed }))

enableAutoUnmount(afterEach)

it('uses the high-resolution frame at its source aspect ratio without starting a renderer', async () => {
  const page = mount(NailongAvatar)
  const image = page.get('img')
  expect(image.attributes('src')).toMatch(/models\/nailong\/full-hd\.png$/)
  expect(image.attributes('width')).toBe('1076')
  expect(image.attributes('height')).toBe('1462')
  expect(page.find('filter').exists()).toBe(false)
  expect(page.find('canvas, select').exists()).toBe(false)
  expect(page.emitted('ready')).toBeUndefined()
  await image.trigger('load')
  expect(page.emitted('ready')).toHaveLength(1)
  expect(page.find('[role="status"]').exists()).toBe(false)
  page.vm.setState('listening')
  page.vm.applyExpressionIntent({ emotion: 'happy' })
  expect(page.get('img').attributes('src')).toBe(image.attributes('src'))
})

it('signals an image failure so the picker can retry or switch partners', async () => {
  const page = mount(NailongAvatar)
  await page.get('img').trigger('error')
  expect(page.emitted('failed')).toHaveLength(1)
  expect(page.vm.isReady()).toBe(false)
  expect(page.get('[role="status"]').text()).toContain('重新选择')
})

describe('Nailong blink overlay', () => {
  const lids = 'svg.eyelids'

  beforeEach(() => {
    vi.useFakeTimers()
    // Keep requestAnimationFrame timestamps on the same clock as performance.now.
    vi.spyOn(performance, 'now').mockImplementation(() => Date.now())
    vi.stubGlobal('requestAnimationFrame', (tick: FrameRequestCallback) =>
      window.setTimeout(() => tick(performance.now()), 16))
    vi.stubGlobal('cancelAnimationFrame', (id: number) => window.clearTimeout(id))
    vi.spyOn(document, 'hidden', 'get').mockReturnValue(false)
    motionAllowed.value = true
  })

  afterEach(() => {
    vi.unstubAllGlobals()
    vi.restoreAllMocks()
    vi.useRealTimers()
  })

  async function advance(ms: number) {
    vi.advanceTimersByTime(ms)
    await nextTick()
  }

  async function enterBlink() {
    const page = mount(NailongAvatar)
    await page.get('img').trigger('load')
    expect(page.find(lids).exists()).toBe(false)
    // Observe the first blink without depending on its random delay or frame count.
    for (let t = 0; t < 3000 && !page.find(lids).exists(); t += 20) await advance(20)
    expect(page.get(lids).attributes('aria-hidden')).toBe('true')
    const image = page.get('img')
    expect(page.get(lids).attributes('viewBox')).toBe(
      `0 0 ${image.attributes('width')} ${image.attributes('height')}`
    )
    return page
  }

  it('briefly overlays the eyelids and restores the same original image', async () => {
    const page = await enterBlink()
    const image = page.get('img').element
    await advance(320)
    expect(page.find(lids).exists()).toBe(false)
    expect(page.get('img').element).toBe(image)
    expect(page.emitted('ready')).toHaveLength(1)
  })

  it('opens the eyes and stops scheduling when study motion is turned off', async () => {
    const page = await enterBlink()
    motionAllowed.value = false
    await nextTick()
    expect(page.find(lids).exists()).toBe(false)
    expect(vi.getTimerCount()).toBe(0)
    await advance(5000)
    expect(page.find(lids).exists()).toBe(false)
  })

  it('cancels a blink when the page becomes hidden', async () => {
    const page = await enterBlink()
    vi.spyOn(document, 'hidden', 'get').mockReturnValue(true)
    vi.spyOn(document, 'visibilityState', 'get').mockReturnValue('hidden')
    document.dispatchEvent(new Event('visibilitychange'))
    await nextTick()
    expect(page.find(lids).exists()).toBe(false)
    expect(vi.getTimerCount()).toBe(0)
  })

  it('cancels pending frames and leaves no timer when switching away', async () => {
    const page = await enterBlink()
    page.unmount()
    expect(vi.getTimerCount()).toBe(0)
    document.dispatchEvent(new Event('visibilitychange'))
    await advance(3000)
    expect(vi.getTimerCount()).toBe(0)
  })
})

describe('Nailong laugh playback', () => {
  const toggle = '.laugh-toggle'
  const clip = 'video.laugh-clip'

  beforeEach(() => {
    motionAllowed.value = true
    vi.spyOn(document, 'hidden', 'get').mockReturnValue(false)
    vi.spyOn(HTMLMediaElement.prototype, 'readyState', 'get').mockReturnValue(2)
    vi.spyOn(HTMLMediaElement.prototype, 'play').mockResolvedValue()
    vi.spyOn(HTMLMediaElement.prototype, 'pause').mockImplementation(() => {})
  })

  afterEach(() => {
    vi.restoreAllMocks()
    vi.unstubAllGlobals()
  })

  async function readyAvatar() {
    const page = mount(NailongAvatar)
    await page.get('img').trigger('load')
    expect(page.get(toggle).text()).toContain('捧腹大笑')
    expect(page.get(toggle).attributes('aria-pressed')).toBe('false')
    expect(page.get(clip).classes()).not.toContain('visible')
    return page
  }

  async function playingAvatar() {
    const page = await readyAvatar()
    await page.get(toggle).trigger('click')
    await flushPromises()
    expect(page.get(clip).classes()).toContain('visible')
    vi.mocked(HTMLMediaElement.prototype.pause).mockClear()
    return page
  }

  it('plays on demand, restores the original frame at the end and allows replay or stop', async () => {
    const page = await readyAvatar()
    const still = page.get('img').element
    const video = page.get<HTMLVideoElement>(clip)
    expect(video.attributes('src')).toMatch(/models\/nailong\/laugh\.mp4\?v=2$/)
    expect(video.element.autoplay).toBe(false)
    expect(video.element.muted).toBe(false)
    expect(video.element.loop).toBe(false)
    expect(HTMLMediaElement.prototype.play).not.toHaveBeenCalled()
    await page.get(toggle).trigger('click')
    await flushPromises()
    expect(video.classes()).toContain('visible')
    expect(page.get(toggle).text()).toContain('停止动作')
    await video.trigger('ended')
    expect(page.get(toggle).attributes('aria-pressed')).toBe('false')
    expect(video.classes()).not.toContain('visible')
    expect(page.get('img').element).toBe(still)
    video.element.currentTime = 4
    await page.get('.laugh-hit').trigger('click')
    await flushPromises()
    expect(video.element.currentTime).toBe(0)
    expect(video.element.muted).toBe(false)
    expect(HTMLMediaElement.prototype.play).toHaveBeenCalledTimes(2)
    vi.mocked(HTMLMediaElement.prototype.pause).mockClear()
    await page.get(toggle).trigger('click')
    expect(HTMLMediaElement.prototype.pause).toHaveBeenCalled()
    expect(video.classes()).not.toContain('visible')
    expect(page.emitted('ready')).toHaveLength(1)
  })

  it.each(['blur', 'pagehide'])('stops sound on %s and blocks unsolicited media resumes', async event => {
    const page = await playingAvatar()
    const video = page.get<HTMLVideoElement>(clip)
    window.dispatchEvent(new Event(event))
    await nextTick()
    expect(video.element.pause).toHaveBeenCalledOnce()
    expect(video.classes()).not.toContain('visible')
    await video.trigger('play')
    expect(video.element.pause).toHaveBeenCalledTimes(2)
    expect(page.get(toggle).attributes('aria-pressed')).toBe('false')
  })

  it('keeps the still usable and allows retry after a playback error', async () => {
    const page = await readyAvatar()
    vi.mocked(HTMLMediaElement.prototype.play).mockRejectedValueOnce(new Error('Playback failed'))
    await page.get(toggle).trigger('click')
    await flushPromises()
    expect(page.get('.laugh-error').text()).toContain('重试')
    expect(page.emitted('failed')).toBeUndefined()
    expect(page.vm.isReady()).toBe(true)
    expect(page.get(toggle).attributes('aria-pressed')).toBe('false')
    await page.get(toggle).trigger('click')
    await flushPromises()
    expect(page.get(clip).classes()).toContain('visible')
    expect(page.find('.laugh-error').exists()).toBe(false)
    await page.get(clip).trigger('ended')
  })

  it('ignores late playback completion after the page becomes hidden', async () => {
    const page = await readyAvatar()
    let resolvePlay!: () => void
    vi.mocked(HTMLMediaElement.prototype.play).mockReturnValueOnce(
      new Promise<void>(resolve => { resolvePlay = resolve }),
    )
    await page.get(toggle).trigger('click')
    expect(page.get(toggle).attributes('aria-pressed')).toBe('true')
    vi.mocked(HTMLMediaElement.prototype.pause).mockClear()
    vi.spyOn(document, 'hidden', 'get').mockReturnValue(true)
    document.dispatchEvent(new Event('visibilitychange'))
    resolvePlay()
    await flushPromises()
    expect(HTMLMediaElement.prototype.pause).toHaveBeenCalled()
    expect(page.get(toggle).attributes('aria-pressed')).toBe('false')
    expect(page.get(clip).classes()).not.toContain('visible')
    expect(page.find('.laugh-error').exists()).toBe(false)
  })

  it('waits for a decoded frame and drops the callback when switching partners', async () => {
    const page = await readyAvatar()
    const video = page.get<HTMLVideoElement>(clip).element
    video.requestVideoFrameCallback = vi.fn(() => 42)
    video.cancelVideoFrameCallback = vi.fn()
    await page.get(toggle).trigger('click')
    await flushPromises()
    expect(video.requestVideoFrameCallback).toHaveBeenCalledOnce()
    expect(video.classList.contains('visible')).toBe(false)
    vi.mocked(video.pause).mockClear()
    page.unmount()
    expect(video.cancelVideoFrameCallback).toHaveBeenCalledWith(42)
    expect(video.pause).toHaveBeenCalled()
  })

  it('stops playback when motion is disabled and removes the animated controls', async () => {
    const page = await playingAvatar()
    motionAllowed.value = false
    await nextTick()
    expect(HTMLMediaElement.prototype.pause).toHaveBeenCalled()
    expect(page.find(clip).exists()).toBe(false)
    expect(page.find(toggle).exists()).toBe(false)
    expect(page.find('img').exists()).toBe(true)
  })

  it('yields to conversation and blocks laughter until idle again', async () => {
    const page = await playingAvatar()
    for (const state of ['listening', 'thinking', 'speaking'] as const) {
      page.vm.setState(state)
      await nextTick()
      expect(page.get(toggle).attributes('disabled')).toBeDefined()
      expect(page.get(clip).classes()).not.toContain('visible')
    }
    expect(HTMLMediaElement.prototype.pause).toHaveBeenCalled()
    page.vm.setState('idle')
    await nextTick()
    expect(page.get(toggle).attributes('disabled')).toBeUndefined()
  })

  it('keeps laughter off while speech is decoding even before a state change', async () => {
    const page = await playingAvatar()
    let decoded!: () => void
    vi.stubGlobal('AudioContext', class {
      decodeAudioData = () => new Promise<void>(resolve => { decoded = resolve })
      close = async () => {}
    })
    const speech = page.vm.speak(new ArrayBuffer(1))
    await nextTick()
    expect(HTMLMediaElement.prototype.pause).toHaveBeenCalled()
    expect(page.get(toggle).attributes('disabled')).toBeDefined()
    page.vm.stopSpeech()
    decoded()
    await speech
    expect(page.get(toggle).attributes('disabled')).toBeUndefined()
  })
})
