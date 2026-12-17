import { enableAutoUnmount, mount } from '@vue/test-utils'
import { nextTick } from 'vue'
import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import ExpressionAvatar from '@/components/speaking/ExpressionAvatar.vue'

const motionAllowed = await vi.hoisted(async () => (await import('vue')).ref(true))
vi.mock('@/composables/studyMotion', () => ({ motionAllowed }))

enableAutoUnmount(afterEach)
beforeEach(() => {
  vi.useFakeTimers()
  motionAllowed.value = true
  vi.spyOn(document, 'hidden', 'get').mockReturnValue(false)
  vi.spyOn(HTMLMediaElement.prototype, 'play').mockResolvedValue()
  vi.spyOn(HTMLMediaElement.prototype, 'pause').mockImplementation(() => {})
})
afterEach(() => {
  vi.restoreAllMocks()
  vi.useRealTimers()
})

async function readyAvatar() {
  const page = mount(ExpressionAvatar)
  for (const image of page.findAll('svg image')) await image.trigger('load')
  return page
}

it('cycles all six cutouts in order, holding each for two seconds without an outline', async () => {
  const page = mount(ExpressionAvatar)
  const images = page.findAll('svg image')
  const frame = () => page.get('svg[data-frame]').attributes('data-frame')
  expect(images).toHaveLength(6)
  expect(page.find('svg [stroke]').exists()).toBe(false)
  for (const [index, image] of images.entries()) {
    expect(image.attributes('href')).toContain(`models/expressions/${index + 1}.jpg`)
    expect(image.attributes('clip-path')).toContain('url(#')
    expect(page.emitted('ready')).toBeUndefined()
    await image.trigger('load')
  }
  expect(page.emitted('ready')).toHaveLength(1)
  for (let i = 1; i <= 6; i++) {
    await vi.advanceTimersByTimeAsync(1999)
    expect(frame()).toBe(String(i))
    await vi.advanceTimersByTimeAsync(1)
    expect(frame()).toBe(String(i % 6 + 1))
  }
  page.unmount()
  expect(vi.getTimerCount()).toBe(0)
})

it('respects reduced motion and pauses when the tab is hidden', async () => {
  motionAllowed.value = false
  const page = await readyAvatar()
  const frame = () => page.get('svg[data-frame]').attributes('data-frame')
  await vi.advanceTimersByTimeAsync(2300)
  expect(frame()).toBe('1')
  motionAllowed.value = true
  await nextTick()
  await vi.advanceTimersByTimeAsync(2000)
  expect(frame()).toBe('2')
  vi.spyOn(document, 'hidden', 'get').mockReturnValue(true)
  document.dispatchEvent(new Event('visibilitychange'))
  await nextTick()
  const paused = frame()
  await vi.advanceTimersByTimeAsync(2300)
  expect(frame()).toBe(paused)
})

it('plays the edited track only on click and supports replay and manual stop', async () => {
  const page = await readyAvatar()
  const audio = page.get<HTMLAudioElement>('audio')
  const toggle = page.get('button')
  expect(audio.attributes('src')).toContain('models/expressions/voice.mp3')
  expect(audio.element.autoplay).toBe(false)
  expect(audio.element.loop).toBe(false)
  expect(audio.element.play).not.toHaveBeenCalled()
  await toggle.trigger('click')
  expect(toggle.text()).toContain('停止配音')
  await audio.trigger('ended')
  expect(toggle.text()).toContain('播放配音')
  await toggle.trigger('click')
  expect(audio.element.play).toHaveBeenCalledTimes(2)
  vi.mocked(audio.element.pause).mockClear()
  await toggle.trigger('click')
  expect(audio.element.pause).toHaveBeenCalled()
  expect(toggle.text()).toContain('播放配音')
})

it('stops the track for conversation, recording and partner changes', async () => {
  const page = await readyAvatar()
  const toggle = page.get('button')
  const pause = vi.mocked(HTMLMediaElement.prototype.pause)
  await toggle.trigger('click')
  pause.mockClear()
  page.vm.noteActivity()
  await nextTick()
  expect(pause).toHaveBeenCalled()
  expect(toggle.text()).toContain('播放配音')
  await toggle.trigger('click')
  pause.mockClear()
  await page.setProps({ busy: true })
  expect(pause).toHaveBeenCalled()
  expect(toggle.attributes('disabled')).toBeDefined()
  await page.setProps({ busy: false })
  await toggle.trigger('click')
  pause.mockClear()
  page.unmount()
  expect(pause).toHaveBeenCalled()
})
