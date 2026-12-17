import { mount, flushPromises, enableAutoUnmount } from '@vue/test-utils'
import { afterEach, expect, it, vi } from 'vitest'
import { createMemoryHistory, createRouter } from 'vue-router'
import SpeakingView from '@/views/SpeakingView.vue'
import { streamFreeTurn } from '@/api/speaking'
import { defineComponent } from 'vue'

const standIn = defineComponent({
  emits: ['ready'],
  template: '<div />',
  mounted() { this.$emit('ready') },
  methods: { noteActivity() {}, setState() {}, applyExpressionIntent() {}, speak() {}, stopSpeech() {} }
})
enableAutoUnmount(afterEach)
afterEach(() => {
  vi.unstubAllGlobals()
  localStorage.clear()
})

async function renderPage(usePhotoAvatar = false) {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [{ path: '/', component: SpeakingView }]
  })
  await router.push('/')
  const page = mount(SpeakingView, {
    global: { plugins: [router], stubs: {
      Live2dCanvas: standIn, TaffyAvatar: standIn, NailongAvatar: standIn,
      ExpressionAvatar: usePhotoAvatar ? false : standIn,
      SpeakingShadowing: true,
    } }
  })
  await flushPromises()
  return page
}

it('locks during opening playback and restores each level’s own conversation', async () => {
  let resolve!: (r: Response) => void
  const opening = new Promise<Response>((done) => {
    resolve = done
  })
  vi.stubGlobal('fetch', async (url: string) => {
    if (url.endsWith('/topics')) return Response.json([{ id: 'library', title: '图书馆' }])
    if (url.endsWith('/opening')) return opening
    return new Response('audio')
  })
  const page = await renderPage()
  await page.findAll('.sp-tab')[1]!.trigger('click')
  await flushPromises()
  await page.get('.sp-topic-card').trigger('click')
  const [four, six] = page.findAll('.cet-level-btn')
  expect(six!.attributes('disabled')).toBeDefined()
  expect(page.get('[aria-label="切换角色"]').attributes('disabled')).toBeDefined()
  resolve(Response.json({ reply: 'Welcome to CET-4' }))
  await flushPromises()
  await six!.trigger('click')
  expect(page.find('.sp-topic-picker').exists()).toBe(true)
  expect(page.text()).not.toContain('Welcome to CET-4')
  await four!.trigger('click')
  expect(page.get('.sp-scene-title').text()).toBe('图书馆')
  expect(page.text()).toContain('Welcome to CET-4')
})

it('keeps practice history per partner and remembers the selected built-in avatar', async () => {
  vi.stubGlobal('fetch', async (url: string, init?: RequestInit) => {
    if (url.endsWith('/topics')) return Response.json([{ id: 'library', title: '图书馆' }])
    if (url.endsWith('/opening')) {
      const { character } = JSON.parse(String(init?.body))
      return Response.json({ reply: 'Welcome from ' + character })
    }
    return new Response('audio')
  })
  const page = await renderPage()
  const change = async (name: string) => {
    await page.get('[aria-label="切换角色"]').trigger('click')
    await page.get('[data-character="' + name + '"]').trigger('click')
    await flushPromises()
  }
  await page.findAll('.sp-tab')[1]!.trigger('click')
  await flushPromises()
  await page.get('.sp-topic-card').trigger('click')
  await flushPromises()
  expect(page.text()).toContain('Welcome from luna')
  await change('taffy')
  expect(page.text()).not.toContain('Welcome from luna')
  await page.get('.sp-topic-card').trigger('click')
  await flushPromises()
  expect(page.text()).toContain('Welcome from taffy')
  await change('luna')
  expect(page.text()).toContain('Welcome from luna')
  expect(page.text()).not.toContain('Welcome from taffy')
  await change('taffy')
  expect(page.text()).toContain('Welcome from taffy')
  await change('nailong')
  expect(page.text()).not.toContain('Welcome from taffy')
  expect(page.get('.sp-stage-wrap').classes()).toContain('nailong')
  expect(page.get('.sp-stage-wrap').attributes('style') ?? '').not.toContain('studio.svg')
  await page.get('.sp-topic-card').trigger('click')
  await flushPromises()
  expect(page.get('.sp-turn-label').text()).toBe('奶龙')
  await change('taffy')
  expect(page.get('.sp-stage-wrap').attributes('style')).toContain('studio.svg')
  expect(page.get('.sp-turn-body').text()).toBe('Welcome from taffy')
  await change('nailong')
  expect(page.get('.sp-turn-body').text()).toBe('Welcome from nailong')
  page.unmount()
  const fresh = await renderPage()
  expect(fresh.get('.who').text()).toContain('奶龙')
  await fresh.findAll('.sp-tab')[2]!.trigger('click')
  expect(fresh.find('.partners').exists()).toBe(false)
  expect(fresh.get('.sp-stage-wrap').classes()).not.toContain('nailong')
  await fresh.findAll('.sp-tab')[0]!.trigger('click')
  expect(fresh.get('.who').text()).toContain('奶龙')
})

it.each([
  ['taffy', "Hi, I'm Taffy! Welcome to campus radio. What song should we play today?"],
  ['nailong', "Hi, I'm Nailong! Let's practice English together. What made you smile today?"],
  ['expressions', "Hello, class! I'm your English coach, Xiaoyan. Let's try one more sentence together."],
])('previews %s and cancels late audio on a partner change', async (id, greeting) => {
  let signal: AbortSignal | null | undefined
  let audioUrl = ''
  let finish!: (response: Response) => void
  vi.stubGlobal('fetch', async (url: string, init?: RequestInit) => {
    if (url.endsWith('/topics')) return Response.json([{ id: 'library', title: '图书馆' }])
    audioUrl = url
    signal = init?.signal
    return new Promise<Response>(resolve => { finish = resolve })
  })
  localStorage.setItem('cet.speaking.partner', id)
  const page = await renderPage()
  await page.findAll('.sp-tab')[1]!.trigger('click')
  await flushPromises()
  await page.get('.preview').trigger('click')
  expect(page.get('.sp-preview').text()).toBe(greeting)
  expect(audioUrl).toBe(import.meta.env.BASE_URL + 'models/greetings/' + id + '.mp3?v=2')
  expect(page.get('.sp-topic-picker').isVisible()).toBe(false)
  await page.get('[aria-label="切换角色"]').trigger('click')
  await page.get('[data-character="luna"]').trigger('click')
  expect(signal?.aborted).toBe(true)
  finish(new Response('late audio'))
  await flushPromises()
  expect(page.find('.sp-preview').exists()).toBe(false)
  expect(page.get('.sp-topic-picker').isVisible()).toBe(true)
})

it('stops the original soundtrack while Xiaoyan’s English preview is loading', async () => {
  localStorage.setItem('cet.speaking.partner', 'expressions')
  vi.stubGlobal('fetch', () => new Promise(() => {}))
  const page = await renderPage(true)
  for (const image of page.findAll('.portraits image')) await image.trigger('load')
  const audio = page.get<HTMLAudioElement>('.expression-stage audio').element
  vi.spyOn(audio, 'play').mockResolvedValue()
  const pause = vi.spyOn(audio, 'pause').mockImplementation(() => {})
  const dub = page.get('.expression-stage button')
  await dub.trigger('click')
  expect(dub.text()).toContain('停止配音')
  await page.get('.preview').trigger('click')
  expect(pause).toHaveBeenCalled()
  expect(dub.attributes('disabled')).toBeDefined()
  await page.get('.preview').trigger('click')
  expect(dub.attributes('disabled')).toBeUndefined()
  expect(dub.text()).toContain('播放配音')
})

it('keeps local imports on this page and restores the last built-in partner after reload', async () => {
  localStorage.setItem('cet.speaking.partner', 'nailong')
  const page = await renderPage()
  await page.get('[aria-label="切换角色"]').trigger('click')
  const selected = page.get('[data-character="nailong"]')
  expect(selected.attributes('aria-pressed')).toBe('true')
  expect(selected.text()).toContain('Nailong')
  const input = page.get('input[type=file]')
  const manifest = { Version: 3, FileReferences: { Moc: 'model.moc3', Textures: ['texture.png'] } }
  Object.defineProperty(input.element, 'files', { value: [
    new File([JSON.stringify(manifest)], '示例.model3.json'),
    new File(['MOC3'], 'model.moc3'),
    new File(['image'], 'texture.png'),
  ] })
  await input.trigger('change')
  await vi.waitFor(() => expect(page.get('.who').text()).toContain('示例'))
  expect(page.get('.sp-stage-wrap').classes()).not.toContain('nailong')
  page.unmount()
  const next = await renderPage()
  expect(next.get('.who').text()).toContain('奶龙')
  await next.get('[aria-label="切换角色"]').trigger('click')
  expect(next.find('.choice .portrait.local').exists()).toBe(false)
})

it('remembers the photo partner, keeping its own playback control and practice history', async () => {
  vi.stubGlobal('fetch', async (url: string, init?: RequestInit) => {
    if (url.endsWith('/topics')) return Response.json([{ id: 'library', title: '图书馆' }])
    if (url.endsWith('/opening')) return Response.json({ reply: 'Hello ' + JSON.parse(String(init?.body)).character })
    return new Response('audio')
  })
  const page = await renderPage()
  const choose = async (id: string) => {
    await page.get('[aria-label="切换角色"]').trigger('click')
    await page.get(`[data-character="${id}"]`).trigger('click')
    await flushPromises()
  }
  await choose('expressions')
  expect(page.get('.who').text()).toContain('晓艳老师')
  expect(page.get('.preview').attributes('title')).toContain('英语对话音色')
  expect(page.get('.sp-stage-wrap').classes()).toContain('expressions')
  await page.findAll('.sp-tab')[1]!.trigger('click')
  await flushPromises()
  await page.get('.sp-topic-card').trigger('click')
  await flushPromises()
  expect(page.get('.sp-turn-body').text()).toBe('Hello local')
  await choose('luna')
  expect(page.find('.preview').exists()).toBe(true)
  expect(page.find('.sp-turn').exists()).toBe(false)
  await choose('expressions')
  expect(page.get('.sp-turn-label').text()).toBe('晓艳老师')
  await page.findAll('.sp-tab')[2]!.trigger('click')
  expect(page.get('.sp-stage-wrap').classes()).not.toContain('expressions')
  page.unmount()
  const fresh = await renderPage()
  expect(fresh.get('.who').text()).toContain('晓艳老师')
})

it.each([
  ['nailong', 'cet-nailong', 'nailong'],
  ['taffy', 'cet-taffy', 'taffy'],
  ['luna', undefined, 'luna'],
  ['expressions', 'cet-xiaoyan', 'local'],
] as const)('keeps the %s voice in free chat, practice openings and replies', async (id, voice, character) => {
  localStorage.setItem('cet.speaking.partner', id)
  vi.stubGlobal('navigator', { mediaDevices: { getUserMedia: async () => ({ getTracks: () => [] }) } })
  vi.stubGlobal('MediaRecorder', class {
    static isTypeSupported() { return true }
    ondataavailable?: (event: { data: Blob }) => void
    onstop?: () => void
    start() {}
    stop() {
      this.ondataavailable?.({ data: new Blob(['a'.repeat(800)], { type: 'audio/webm' }) })
      this.onstop?.()
    }
  })
  const voices: unknown[] = []
  const turns: unknown[] = []
  const learningEvents: unknown[] = []
  vi.stubGlobal('fetch', async (url: string, init?: RequestInit) => {
    if (url.endsWith('/asr')) return Response.json({ transcript: 'Hi' })
    if (url.endsWith('/topics')) return Response.json([{ id: 'library', title: '图书馆' }])
    const body = JSON.parse(String(init?.body))
    if (url.endsWith('/opening')) return Response.json({ reply: 'Welcome!' })
    if (url.endsWith('/tts')) {
      voices.push(body)
      return new Response('audio')
    }
    if (url === '/api/progress/events') {
      learningEvents.push(body)
      return Response.json({ ok: true })
    }
    turns.push(body)
    const delta = url.endsWith('/free') ? 'Hi there!' : 'Need a book?'
    return new Response('event: text\ndata: ' + JSON.stringify({ delta }) + '\n\n')
  })
  const page = await renderPage()
  async function speak() {
    await page.get('.sp-mic-btn').trigger('click')
    await flushPromises()
    await page.get('.sp-mic-btn').trigger('click')
    await flushPromises()
  }
  await speak()
  expect(page.text()).toContain('Hi there!')
  await page.findAll('.sp-tab')[1]!.trigger('click')
  await flushPromises()
  await page.get('.sp-topic-card').trigger('click')
  await flushPromises()
  await speak()
  expect(page.text()).toContain('Need a book?')
  expect(page.text()).not.toContain('Hi there!')
  expect(learningEvents).toEqual([
    expect.objectContaining({ module: 'speaking', action: 'complete', level: 'cet4', data: { mode: 'free', step: 'turn' } }),
  ])
  expect(turns).toEqual([
    expect.objectContaining({ character, history: [] }),
    expect.objectContaining({ character, topic_id: 'library', history: [{ role: 'assistant', content: 'Welcome!' }] }),
  ])
  expect(voices).toStrictEqual(
    ['Hi there!', 'Welcome!', 'Need a book?'].map(text => voice ? { text, voice } : { text })
  )
  await page.findAll('.sp-tab')[0]!.trigger('click')
  expect(page.text()).toContain('Hi there!')
  expect(page.text()).not.toContain('Need a book?')
  const [four, six] = page.findAll('.cet-level-btn')
  await six!.trigger('click')
  expect(page.find('.sp-turn').exists()).toBe(false)
  await four!.trigger('click')
  expect(page.text()).toContain('Hi there!')
})

it('sends the selected level for free conversation', async () => {
  const send = vi.fn<[string, RequestInit], Promise<Response>>().mockResolvedValue(new Response(''))
  vi.stubGlobal('fetch', send)
  await streamFreeTurn('Hello', [], 'cet6').next()
  expect(JSON.parse(send.mock.calls[0]![1].body as string).level).toBe('cet6')
})
