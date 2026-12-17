import { afterEach, beforeEach, expect, it, vi } from 'vitest'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import ModelSettings from '@/components/settings/ModelSettings.vue'
import type { Channel } from '@/api/modelSettings'

const main: Channel = {
  id: 'main', title: '主文本模型', description: '通用生成', source: 'environment',
  configured: true, has_key: true, protocol: 'openai', protocols: ['openai', 'anthropic'],
  model: 'demo', base_url: 'https://example.org/v1', voice: '', male_voice: '', testable: true
}
const chat: Channel = { ...main, id: 'chat', title: '首页对话', source: 'inherited', protocols: ['openai','anthropic'] }
const tts: Channel = {
  ...main, id: 'tts', title: '语音合成', source: 'default', has_key: false, protocol: 'edge',
  protocols: ['edge', 'minimax'], model: '', base_url: '', voice: 'female', male_voice: 'male', testable: false
}
const snapshot = { revision: 'r1', channels: [main, chat, tts], embedding_dim: 1536 }
const fetchMock = vi.fn()
const respond = (data: unknown, status = 200) => fetchMock.mockResolvedValueOnce(new Response(JSON.stringify(data), { status }))
const body = (i: number) => JSON.parse(fetchMock.mock.calls[i][1].body)
const changed = vi.fn()
let view: VueWrapper
const channel = (index: number) => view.findAll('.channels button')[index].trigger('click')
const selectModel = async (name = 'selected') => {
  respond({ models: ['other', name] })
  await view.get('.discover').trigger('click')
  await flushPromises()
  expect(view.get<HTMLSelectElement>('.model-choice').element.value).toBe('')
  await view.get('.model-choice').setValue(name)
}
const submit = () => view.get('form').trigger('submit')
const password = () => view.get<HTMLInputElement>('input[type=password]')

beforeEach(async () => {
  fetchMock.mockReset()
  changed.mockClear()
  window.addEventListener('cet-models-updated', changed)
  vi.stubGlobal('fetch', fetchMock)
  respond(snapshot)
  view = mount(ModelSettings)
  await flushPromises()
})
afterEach(() => {
  view.unmount()
  window.removeEventListener('cet-models-updated', changed)
  vi.unstubAllGlobals()
})

it('uses revisioned writes and a separate confirmed reset without sending a blank key', async () => {
  expect(view.text()).toContain('继承主文本')
  await channel(1)
  respond({ ...snapshot, revision: 'r2', channels: [main, { ...chat, source: 'custom' }, tts] })
  await submit()
  await flushPromises()
  expect(body(1)).toEqual({ revision: 'r1', model: 'demo', protocol: 'openai', base_url: main.base_url })
  expect(changed).toHaveBeenCalledOnce()
  await view.get('button.reset').trigger('click')
  expect(fetchMock).toHaveBeenCalledTimes(2)
  respond(snapshot)
  await view.get('.controls .primary').trigger('click')
  await flushPromises()
  expect(fetchMock.mock.calls.map(([url, options]) => [url, options.method, options.headers['X-CET-Settings']])).toEqual([
    ['/api/settings/models', 'GET', '1'],
    ['/api/settings/models/chat', 'PUT', '1'],
    ['/api/settings/models/chat?revision=r2', 'DELETE', '1']
  ])
  expect(changed).toHaveBeenCalledTimes(2)
  expect(view.find('button.reset').exists()).toBe(false)
})

it('clears typed keys on channel, protocol and URL changes and requires re-entry for remote endpoints', async () => {
  await password().setValue('only-for-main')
  await channel(1)
  expect(password().element.value).toBe('')
  await password().setValue('only-for-chat')
  await view.get('form select').setValue('anthropic')
  expect(password().element.value).toBe('')
  await password().setValue('another-key')
  await view.get('input[type=url]').setValue('https://another.example.org/')
  expect(password().element.value).toBe('')
  expect(password().element.required).toBe(true)
  await submit()
  expect(fetchMock).toHaveBeenCalledOnce()
  await channel(0)
  await view.get('input[type=url]').setValue('http://localhost:8080/v1')
  expect(password().element.required).toBe(false)
  await selectModel()
  respond(snapshot)
  await submit()
  await flushPromises()
  expect(body(1).api_key).toBeUndefined()
  expect(body(2).model).toBe('selected')
})

it('tests the draft without saving or displaying a submitted key in errors', async () => {
  await password().setValue('never-store-this')
  await selectModel()
  respond({ detail: '连接失败 never-store-this' }, 400)
  await view.get('.controls button[type=button]').trigger('click')
  await flushPromises()
  expect(fetchMock.mock.calls[2][0]).toBe('/api/settings/models/main/test')
  expect(fetchMock.mock.calls[2][1].method).toBe('POST')
  expect(body(2).api_key).toBe('never-store-this')
  expect(view.get('[role=alert]').text()).toContain('连接失败')
  expect(view.text()).not.toContain('never-store-this')
  expect(JSON.stringify(localStorage)).not.toContain('never-store-this')
  expect(changed).not.toHaveBeenCalled()
})

it('separates speaking, passage and narrator controls for both providers', async () => {
  await channel(2)
  const voices = view.findAll('input[list=cet-tts-voices]')
  const rates = view.findAll('input[type=number]')
  expect(voices).toHaveLength(4)
  expect(rates).toHaveLength(4)
  await voices[0].setValue('en-US-AriaNeural')
  await voices[1].setValue('en-GB-SoniaNeural')
  await rates[0].setValue('0.85')
  await rates[2].setValue('1.15')
  expect(view.text()).not.toContain('测试连接')
  respond(snapshot)
  await submit()
  await flushPromises()
  expect(body(1)).toMatchObject({ revision: 'r1', protocol: 'edge', base_url: '', model: '', voice: 'en-US-AriaNeural', male_voice: 'male',
    speech: { speaking_speed: 0.85, listening_female: 'en-GB-SoniaNeural', listening_male: 'male',
      narrator: 'female', cet4_speed: 1, cet6_speed: 1.15, narrator_speed: 1 } })
  await view.get('form select').setValue('minimax')
  await password().setValue('new-key')
  const reference = view.get('.dev-reference')
  expect(reference.text()).toContain('speech-2.8-turbo')
  expect(reference.text()).toContain('https://api.minimaxi.chat/v1')
  expect(reference.text()).toContain('Indonesian_casual_reporter_vv2')
  expect(reference.text()).toContain('四级 1.0× · 六级 1.25×')
  await view.get('.model-choice').setValue('speech-2.8-turbo')
  respond(snapshot)
  await submit()
  await flushPromises()
  expect(body(2)).toMatchObject({ protocol: 'minimax', voice: 'Portuguese_SmartYoungGirl', api_key: 'new-key' })
  expect(body(2)).not.toHaveProperty('male_voice')
  expect(body(2).speech).toMatchObject({ cet6_speed: 1.25, listening_male: 'English_Resonant_Man', narrator: 'English_radiant_girl' })
  expect(view.find('input[type=password]').exists()).toBe(false)
})

it('can switch through the compact picker, retry a stale revision and test without persisting', async () => {
  await view.get('.mobile-picker select').setValue('chat')
  await view.get('form select').setValue('anthropic')
  await password().setValue('new-secret')
  await selectModel('demo-chat')
  respond({ detail: '配置已在其他页面更新。' }, 409)
  await submit()
  await flushPromises()
  expect(body(2)).toMatchObject({ protocol: 'anthropic', base_url: 'https://api.anthropic.com' })
  respond({ ...snapshot, revision: 'r3' })
  await view.get('[role=alert] button').trigger('click')
  await flushPromises()
  expect(password().element.value).toBe('')
  respond({ message: '连接成功。' })
  await view.get('.controls button[type=button]').trigger('click')
  await flushPromises()
  expect(fetchMock.mock.calls[4][0]).toBe('/api/settings/models/chat/test')
  expect(body(4).revision).toBe('r3')
  expect(view.get('[role=status]').text()).toContain('连接成功')
  expect(changed).not.toHaveBeenCalled()
})

it('discovers models before submitting the new main protocol and drops stale results', async () => {
  expect(view.find('input[maxlength="200"]').exists()).toBe(false)
  await view.get('form select').setValue('anthropic')
  expect(view.get<HTMLInputElement>('input[type=url]').element.value).toBe('https://api.anthropic.com')
  expect(view.get<HTMLButtonElement>('.discover').element.disabled).toBe(true)
  await password().setValue('demo-key')
  await selectModel('claude-test')
  expect(fetchMock.mock.calls[1][0]).toBe('/api/settings/models/main/list')
  expect(body(1)).toMatchObject({ protocol: 'anthropic', model: '', api_key: 'demo-key' })
  expect(changed).not.toHaveBeenCalled()
  await password().setValue('changed-key')
  expect(view.text()).not.toContain('claude-test')
  expect(view.get<HTMLButtonElement>('button[type=submit]').element.disabled).toBe(true)
  await selectModel('new-model')
  respond(snapshot)
  await submit()
  await flushPromises()
  expect(body(3)).toMatchObject({ protocol: 'anthropic', model: 'new-model', api_key: 'changed-key' })
})

it('can discover with a saved credential, filter long lists and recover from failures', async () => {
  respond({ detail: '没有读取权限' }, 502)
  await view.get('.discover').trigger('click')
  await flushPromises()
  expect(view.get('[role=alert]').text()).toContain('没有读取权限')
  expect(body(1)).not.toHaveProperty('api_key')
  respond({ models: Array.from({length: 30}, (_, i) => 'model-' + i) })
  await view.get('.discover').trigger('click')
  await flushPromises()
  await view.get('input[type=search]').setValue('model-28')
  expect(view.findAll('.model-choice option')).toHaveLength(2)
  await view.get('.model-choice').setValue('model-28')
  await view.get('input[type=url]').setValue('https://different.example/v1')
  expect(view.find('input[type=search]').exists()).toBe(false)
  expect(view.text()).not.toContain('model-28')
})
