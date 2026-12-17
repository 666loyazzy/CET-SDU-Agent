import { afterEach, expect, it, vi } from 'vitest'
import { flushPromises, mount, type VueWrapper } from '@vue/test-utils'
import { nextTick } from 'vue'
import TopNav from '@/components/TopNav.vue'
import TranslationView from '@/views/TranslationView.vue'

let page: VueWrapper

afterEach(() => {
  page?.unmount()
  vi.unstubAllGlobals()
  localStorage.clear()
  document.documentElement.removeAttribute('data-theme')
})

it('keeps the home chat at / and orders the study modules before the pinned market', async () => {
  page = mount(TopNav, { props: { active: 'chat' } })
  const links = page.findAll('.cet-nav-link')
  expect(links.map(a => [a.text(), a.attributes('href')?.split('#')[1]])).toEqual([
    ['首页', '/'], ['词汇', '/typing'], ['阅读', '/reading'], ['听力', '/listening'],
    ['翻译', '/translation'], ['作文', '/writing'], ['真题带练', '/coach'], ['限时模考', '/exam'],
    ['口语', '/speaking'], ['发音训练', '/pronunciation'], ['进度', '/progress'], ['游戏', '/games'], ['方法市场', '/skills'],
  ])
  expect(page.get('[aria-current="page"]').text()).toBe('首页')
  await page.setProps({ active: 'skills' })
  expect(page.get('[aria-current="page"]').text()).toBe('方法市场')
})

it('opens four translation activities without creating a chat', () => {
  page = mount(TranslationView)
  expect(page.get('h1').text()).toBe('翻译训练')
  expect(page.get('[aria-current="page"]').text()).toBe('翻译')
  for (const name of ['热词积累', '逐句训练', '段落实战', '全文思维树']) expect(page.text()).toContain(name)
})

it('emits home from both links for plain clicks within chat and leaves native navigation intact', async () => {
  page = mount(TopNav, { props: { active: 'chat' } })
  const home = page.get('[aria-current="page"]')
  const brand = page.get('.cet-brand')
  // Exercise native hash navigation without asking jsdom to change documents.
  home.element.setAttribute('href', '#/')
  brand.element.setAttribute('href', '#/')
  await home.trigger('click')
  await brand.trigger('click')
  await home.trigger('click', { ctrlKey: true })
  await home.trigger('click', { button: 2 })
  await page.setProps({ active: 'writing' })
  await brand.trigger('click')
  expect(page.emitted('home')).toHaveLength(2)
  expect(page.emitted<MouseEvent[]>('home')![0][0].defaultPrevented).toBe(false)
})

it('opens and dismisses settings without changing theme or motion', async () => {
  page = mount(TopNav, { props: { active: 'writing' } })
  expect(page.find('[aria-label*="学习动效"]').exists()).toBe(false)
  const dialog = document.querySelector<HTMLDialogElement>('#cet-settings')!
  // jsdom does not yet implement the native dialog methods.
  dialog.showModal = vi.fn()
  dialog.close = vi.fn()
  await page.get('button[aria-label="设置"]').trigger('click')
  expect(dialog.showModal).toHaveBeenCalledOnce()
  expect(dialog.querySelector('input,select,textarea')).toBeNull()
  dialog.querySelector<HTMLButtonElement>('button[aria-label="关闭设置"]')!.click()
  expect(dialog.close).toHaveBeenCalledOnce()
  expect(localStorage.getItem('cet-motion')).toBeNull()
  expect(document.documentElement.dataset.theme).toBe('light')
  await page.get('button[title="切换深色"]').trigger('click')
  expect(document.documentElement.dataset.theme).toBe('dark')
})

it('only loads model settings on entry and goes back to the settings menu on native close', async () => {
  const get = vi.fn().mockResolvedValue(new Response(JSON.stringify({ detail: '无法读取' }), { status: 403 }))
  vi.stubGlobal('fetch', get)
  page = mount(TopNav, { props: { active: 'writing' } })
  const dialog = document.querySelector<HTMLDialogElement>('#cet-settings')!
  const entry = () => dialog.querySelector<HTMLButtonElement>('[aria-label="模型配置"]')!
  expect(get).not.toHaveBeenCalled()
  entry().click()
  await flushPromises()
  expect(dialog.querySelector('h2')?.textContent).toBe('模型配置')
  expect(dialog.querySelector('[role="alert"]')?.textContent).toContain('无法读取')
  dialog.querySelector<HTMLButtonElement>('[aria-label="返回设置"]')!.click()
  await nextTick()
  expect(dialog.querySelector('h2')?.textContent).toBe('设置')
  entry().click()
  await nextTick()
  dialog.dispatchEvent(new Event('close'))
  await nextTick()
  expect(dialog.querySelector('h2')?.textContent).toBe('设置')
})
