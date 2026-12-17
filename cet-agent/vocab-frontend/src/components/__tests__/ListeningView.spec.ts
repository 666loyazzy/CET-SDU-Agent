import { mount, flushPromises } from '@vue/test-utils'
import { beforeEach, afterEach, describe, expect, it, vi } from 'vitest'
import ListeningView from '@/views/ListeningView.vue'
import * as content from '@/api/listening'
import * as practice from '@/api/listeningPractice'
import { routeLocationKey } from 'vue-router'
import { trackLearning } from '@/utils/learningTrail'

vi.mock('@/utils/learningTrail', () => ({ trackLearning: vi.fn() }))
vi.mock('@/api/listening', () => ({
  fetchPassage: vi.fn(),
  audioUrl: (id: number, source: string) => '/audio/' + id + '?source=' + source,
  fetchSets: vi.fn(), fetchSet: vi.fn(), fetchTags: vi.fn(), fetchGenerated: vi.fn(),
  regenerateAnalysis: vi.fn(), regenerateAudio: vi.fn(), deleteGenerated: vi.fn(),
  streamTutorChat: vi.fn(), SECTION_ICON: {}, SECTION_LABEL: { news: '新闻' },
}))
vi.mock('@/api/listeningPractice', () => ({
  locateQuestionEvidence: vi.fn(), attemptHistory: vi.fn(), submitAttempt: vi.fn(), revealAttempt: vi.fn(),
}))
vi.mock('element-plus', () => ({ ElMessage: { error: vi.fn(), success: vi.fn(), warning: vi.fn() }, ElMessageBox: {} }))
const passage = {
  id: 1, level: 'cet4', set_no: 1, section: 'news', index_in_section: 1,
  tags: [], transcript: 'Research helps people.', speakers: 'single',
  audio_start_sec: null, audio_end_sec: null,
  questions: [{ id: 1, q_no: 1, stem: 'What?', options: { A: 'One', B: 'Two', C: 'Three', D: 'Four' }, answer: null }],
}
const saved = {
  id: 'attempt-test', source: 'exam', passage_id: 1, created_at: '2026-09-23T10:00:00Z',
  correct: 1, graded: 1, total: 1, score: 100, script_viewed: false, analysis: null,
  questions: [{ q_no: 1, user_answer: 'B', answer: 'B', is_correct: true }],
}
let wrapper: ReturnType<typeof mount>
const button = (text: string) => wrapper.findAll('button').find(b => b.text().includes(text))!
beforeEach(() => {
  localStorage.removeItem('cet-listening-last-v1:CET-4')
  localStorage.removeItem('cet-listening-last-v1:CET-6')
  vi.clearAllMocks()
  vi.spyOn(HTMLMediaElement.prototype, 'pause').mockImplementation(() => {})
  vi.spyOn(HTMLMediaElement.prototype, 'play').mockResolvedValue()
  vi.mocked(content.fetchSets).mockResolvedValue([{ level: 'cet4', set_no: 1, exam_year: 2025, exam_month: 6, passage_count: 1 }])
  vi.mocked(content.fetchSet).mockResolvedValue({ passages: [structuredClone(passage)] } as any)
  vi.mocked(content.fetchTags).mockResolvedValue([])
  vi.mocked(content.fetchGenerated).mockResolvedValue([{ ...structuredClone(passage), is_generated: true, has_audio: true }] as any)
  vi.mocked(practice.attemptHistory).mockResolvedValue([])
  vi.mocked(practice.submitAttempt).mockResolvedValue(structuredClone(saved) as any)
  wrapper = mount(ListeningView, { global: { stubs: {
    TopNav: true, GenerateListeningDialog: true, ListeningStudy: true, ListeningCoach: { template: '<div />', methods: { stop() {} } },
  } } })
})
afterEach(() => { wrapper.unmount(); vi.restoreAllMocks(); vi.unstubAllGlobals() })

describe('listening submission flow', () => {
  it.each(['0','1'])('opens intensive listening at sentence index %s as assisted practice', async index => {
    await flushPromises()
    wrapper.unmount()
    vi.mocked(content.fetchSet).mockResolvedValueOnce({
      set_no:1, passages:[{...structuredClone(passage), transcript:'First sentence. Second sentence.'}],
    } as any)
    const focusEvidence = vi.fn()
    wrapper = mount(ListeningView, {global:{
      provide: { [routeLocationKey as symbol]: {query: {source:'exam', passage:'1', index}} },
      stubs: {TopNav:true, GenerateListeningDialog:true, ListeningStudy:{template:'<div />', methods:{focusEvidence}},
        ListeningCoach:{template:'<div />', methods:{stop() {}}}},
    }})
    await flushPromises()
    expect(focusEvidence).toHaveBeenCalledWith(index === '0' ? 0 : 16)
    expect(wrapper.get('.lis-question-stem').text()).toContain('What?')
    expect(trackLearning).toHaveBeenCalledTimes(1)
    expect(trackLearning).toHaveBeenCalledWith('listening', 'hint', 'cet4',
      expect.objectContaining({ material_id:1, source:'exam', step:'script', assisted:true }))
    await button('隐藏原文与题干').trigger('click')
    await wrapper.findAll('.lis-option')[1].trigger('click')
    await button('提交本段答案').trigger('click')
    await flushPromises()
    expect(practice.submitAttempt).toHaveBeenCalledWith(expect.objectContaining({ script_viewed:true }))
  })
  it('uses the fresh source, ignores old resume parameters and keeps the transcript hidden', async () => {
    await flushPromises()
    wrapper.unmount()
    const fetcher = vi.fn().mockResolvedValue(Response.json({source:'ai', material_id:1}))
    vi.stubGlobal('fetch',fetcher)
    wrapper = mount(ListeningView, {global:{
      provide: { [routeLocationKey as symbol]: {query: {fresh:'1', source:'exam', passage:'7', index:'0'}} },
      stubs: {TopNav:true, GenerateListeningDialog:true, ListeningStudy:true,
        ListeningCoach:{template:'<div />', methods:{stop() {}}}},
    }})
    await flushPromises()
    expect(fetcher).toHaveBeenCalledWith('/api/progress/fresh?level=cet4&module=listening')
    expect(wrapper.get('.lis-question-stem').text()).toBe('听录音作答')
    expect(trackLearning).not.toHaveBeenCalled()
    await wrapper.findAll('.lis-option')[1].trigger('click')
    await button('提交本段答案').trigger('click')
    await flushPromises()
    expect(practice.submitAttempt).toHaveBeenCalledWith(expect.objectContaining({
      source:'ai', passage_id:1, script_viewed:false,
    }))
  })
  it.each([false, true])('opens an assigned passage from another set and remembers a hidden transcript (opened=%s)', async opened => {
    await flushPromises()
    wrapper.unmount()
    const target = { ...structuredClone(passage), id: 7, set_no: 2 }
    vi.mocked(content.fetchPassage).mockResolvedValue(target as any)
    vi.mocked(content.fetchSet).mockImplementation(async (_, set) => ({
      passages: [structuredClone(set === 2 ? target : passage)],
    } as any))
    vi.mocked(practice.submitAttempt).mockResolvedValue({ ...saved, passage_id: 7, script_viewed: opened } as any)
    wrapper = mount(ListeningView, {global:{
      provide: { [routeLocationKey as symbol]: {query: {source:'exam', passage:'7'}} },
      stubs: {TopNav:true, GenerateListeningDialog:true, ListeningStudy:true,
        ListeningCoach:{template:'<div />', methods:{stop() {}}}},
    }})
    await flushPromises()
    expect(content.fetchPassage).toHaveBeenCalledWith(7)
    expect(wrapper.get('.lis-question-stem').text()).toBe('听录音作答')
    expect(trackLearning).not.toHaveBeenCalled()
    if (opened) {
      await button('显示原文与题干').trigger('click')
      await button('隐藏原文与题干').trigger('click')
      expect(trackLearning).toHaveBeenCalledWith('listening', 'hint', 'cet4',
        expect.objectContaining({material_id:7, source:'exam', step:'script'}))
    }
    await wrapper.findAll('.lis-option')[1].trigger('click')
    await button('提交本段答案').trigger('click')
    await flushPromises()
    expect(practice.submitAttempt).toHaveBeenCalledWith(expect.objectContaining({
      passage_id:7, source:'exam', answers:{1:'B'}, script_viewed:opened,
    }))
  })
  it('shows the selected option immediately and lets users change it before submitting', async () => {
    await flushPromises()
    const options = wrapper.findAll('.lis-option')
    await options[0].trigger('click')
    expect(options[0].attributes('aria-pressed')).toBe('true')
    expect(options[0].text()).toContain('已选')
    expect(button('提交本段答案').attributes('disabled')).toBeUndefined()
    await options[1].trigger('keydown', { key: ' ' })
    expect(options[0].attributes('aria-pressed')).toBe('false')
    expect(options[0].text()).not.toContain('已选')
    expect(options[1].text()).toContain('已选')
    expect(wrapper.find('.lis-answer-line').exists()).toBe(false)
    await button('提交本段答案').trigger('click')
    await flushPromises()
    expect(practice.submitAttempt).toHaveBeenCalledWith(expect.objectContaining({ answers: { 1: 'B' } }))
  })

  it('stops at the segment end without seeking repeatedly or automatically replaying', async () => {
    await flushPromises()
    vi.mocked(content.fetchSet).mockResolvedValueOnce({ passages: [{
      ...structuredClone(passage), audio_start_sec: 10, audio_end_sec: 20,
    }] } as any)
    await wrapper.find('.lis-set-tab').trigger('click')
    await flushPromises()
    const audio = wrapper.find<HTMLAudioElement>('.lis-audio')
    await audio.trigger('loadedmetadata')
    expect(audio.element.currentTime).toBe(10)
    const pause = vi.mocked(audio.element.pause)
    pause.mockClear()
    let paused = false
    vi.spyOn(audio.element, 'paused', 'get').mockImplementation(() => paused)
    pause.mockImplementation(() => { paused = true })
    let playhead = 20.1
    const seek = vi.fn((value: number) => { playhead = value })
    Object.defineProperty(audio.element, 'currentTime', {
      configurable: true, get: () => playhead, set: seek,
    })
    await audio.trigger('timeupdate')
    await audio.trigger('timeupdate')
    await audio.trigger('ended')
    expect(pause).toHaveBeenCalledTimes(1)
    expect(seek).not.toHaveBeenCalled()
    expect(audio.element.play).not.toHaveBeenCalled()
    await audio.trigger('play')
    expect(audio.element.currentTime).toBe(10)
    audio.element.currentTime = 15
    await audio.trigger('play')
    expect(audio.element.currentTime).toBe(15)
  })

  it('keeps the playhead and selected answer when clicking the current passage again', async () => {
    await flushPromises()
    await wrapper.findAll('.lis-option')[1].trigger('click')
    const audio = wrapper.find<HTMLAudioElement>('.lis-audio')
    audio.element.currentTime = 15
    const schedule = vi.spyOn(window, 'requestAnimationFrame')
    await wrapper.find('.lis-passage-item').trigger('click')
    expect(schedule).not.toHaveBeenCalled()
    expect(audio.element.currentTime).toBe(15)
    expect(wrapper.find('.selected').text()).toContain('Two')
  })

  it('waits for diagnosis or an explicit skip before exposing a wrong answer', async () => {
    await flushPromises()
    vi.mocked(practice.submitAttempt).mockResolvedValueOnce({
      ...saved, revealed: false, coach_available: true, correct: 0, score: 0,
      questions: [{ q_no: 1, user_answer: 'A', answer: null, is_correct: false }],
    } as any)
    vi.mocked(practice.revealAttempt).mockResolvedValueOnce({
      ...saved, revealed: true, coach_available: true, correct: 0, score: 0,
      questions: [{ q_no: 1, user_answer: 'A', answer: 'B', is_correct: false }],
    } as any)
    await wrapper.findAll('.lis-option')[0].trigger('click')
    await button('提交本段答案').trigger('click')
    await flushPromises()
    expect(wrapper.find('.reveal-right').exists()).toBe(false)
    expect(wrapper.find('.lis-answer-line').exists()).toBe(false)
    expect(button('显示原文与题干').attributes('disabled')).toBeDefined()
    await button('跳过诊断，显示答案').trigger('click')
    await flushPromises()
    expect(practice.revealAttempt).toHaveBeenCalledWith(saved.id)
    expect(wrapper.find('.lis-answer-line').text()).toContain('B')
    vi.mocked(practice.locateQuestionEvidence).mockResolvedValueOnce({ q_no: 1, reason: '依据说明', origin: 'generated', spans: [{ sentence_id: 1, text: passage.transcript, start: 0, end: 22, audio: { kind: 'speech' } }] })
    await button('定位关键句').trigger('click')
    await flushPromises()
    expect(practice.locateQuestionEvidence).toHaveBeenCalledWith(saved.id, 1)
    expect(wrapper.text()).toContain('依据说明')
    expect(wrapper.text()).toContain('定位并朗读关键句（合成）')
    expect(wrapper.findComponent({ name: 'ListeningStudy' }).props('evidenceRanges')).toEqual([{ start: 0, end: 22 }])
  })

  it('only reveals and locks answers after submitting to the server', async () => {
    await flushPromises()
    expect(button('提交本段答案').attributes('disabled')).toBeDefined()
    await wrapper.findAll('.lis-option')[1].trigger('click')
    expect(wrapper.find('.sel-right').exists()).toBe(false)
    expect(wrapper.find('.lis-answer-line').exists()).toBe(false)
    await button('提交本段答案').trigger('click')
    await flushPromises()
    expect(practice.submitAttempt).toHaveBeenCalledWith(expect.objectContaining({ source: 'exam', answers: { 1: 'B' } }))
    expect(wrapper.find('.sel-right').exists()).toBe(true)
    expect(wrapper.text()).toContain('已保存')
    await wrapper.findAll('.lis-option')[0].trigger('click')
    expect(wrapper.find('.selected').text()).toContain('Two')
    await button('重新作答').trigger('click')
    expect(wrapper.find('.sel-right').exists()).toBe(false)
    expect(wrapper.find('.selected').exists()).toBe(false)
  })
  it('remembers AI listening on reload and clears that choice on returning to the exam', async () => {
    await flushPromises()
    await button('AI 生成').trigger('click')
    await flushPromises()
    wrapper.unmount()
    wrapper = mount(ListeningView, {global:{stubs:{
      TopNav:true, GenerateListeningDialog:true, ListeningStudy:true, ListeningCoach:{template:'<div />', methods:{stop() {}}},
    }}})
    await flushPromises()
    expect(wrapper.find('audio').attributes('src')).toContain('source=ai')
    await button('真题').trigger('click')
    await flushPromises()
    expect(localStorage.getItem('cet-listening-last-v1:CET-4')).toBeNull()
  })
  it('isolates sources even when real and generated passages share an id', async () => {
    await flushPromises()
    await wrapper.findAll('.lis-option')[1].trigger('click')
    await button('AI 生成').trigger('click')
    await flushPromises()
    expect(wrapper.find('.selected').exists()).toBe(false)
    expect(wrapper.find('audio').attributes('src')).toContain('source=ai')
    expect(practice.attemptHistory).toHaveBeenLastCalledWith('ai', 1)
  })
  it('ignores a submission response after the user switches materials', async () => {
    await flushPromises()
    let resolve!: (value: any) => void
    vi.mocked(practice.submitAttempt).mockReturnValue(new Promise(r => { resolve = r }))
    await wrapper.findAll('.lis-option')[1].trigger('click')
    await button('提交本段答案').trigger('click')
    await button('AI 生成').trigger('click')
    await flushPromises()
    resolve(saved)
    await flushPromises()
    expect(wrapper.find('.sel-right').exists()).toBe(false)
    expect(wrapper.text()).not.toContain('· 已保存')
  })
  it('retries a failed request with the same id and payload', async () => {
    await flushPromises()
    vi.mocked(practice.submitAttempt).mockRejectedValueOnce(new Error('network'))
    await wrapper.findAll('.lis-option')[1].trigger('click')
    await button('提交本段答案').trigger('click')
    await flushPromises()
    await button('重试提交').trigger('click')
    await flushPromises()
    expect(vi.mocked(practice.submitAttempt).mock.calls[0][0]).toEqual(vi.mocked(practice.submitAttempt).mock.calls[1][0])
  })
})

describe('subtitle playback events', () => {
  it('advances existing clips only at ended and highlights only after actual playing', async () => {
    await flushPromises()
    const transcript = 'First sentence. Second sentence.'
    vi.mocked(content.fetchSet).mockResolvedValueOnce({ passages: [{
      ...structuredClone(passage), transcript, audio_segments: [
        { index: 1, kind: 'transcript', text: 'First sentence.', url: '/clip/1', filename:'1.mp3' },
        { index: 2, kind: 'transcript', text: 'Second sentence.', url: '/clip/2', filename:'2.mp3' },
      ],
    }] } as any)
    await wrapper.find('.lis-set-tab').trigger('click'); await flushPromises()
    await button('显示原文与题干').trigger('click')
    const study = wrapper.findComponent({ name:'ListeningStudy' })
    study.vm.$emit('follow'); await flushPromises()
    const clip = wrapper.findAll('audio')[1]
    expect(clip.attributes('src')).toBe('/clip/1')
    expect(study.props('playback')).toBeNull()
    await clip.trigger('playing')
    expect(study.props('playback')).toEqual({start:0,end:15})
    await clip.trigger('ended'); await flushPromises()
    expect(clip.attributes('src')).toBe('/clip/2'); expect(study.props('playback')).toBeNull()
    await clip.trigger('playing')
    expect(study.props('playback')).toEqual({start:16,end:32})
    await clip.trigger('ended'); expect(study.props('following')).toBe(false)
    expect(trackLearning).toHaveBeenCalledWith('listening','checkpoint','cet4',
      expect.objectContaining({mode:'intensive', material_id:1, index:1, total:2}))
    expect(trackLearning).toHaveBeenCalledWith('listening','complete','cet4',
      expect.objectContaining({mode:'intensive', material_id:1, index:1, total:2}))
    const main = wrapper.find('.lis-audio'); await main.trigger('play'); await main.trigger('timeupdate')
    expect(study.props('playback')).toBeNull()
  })
  it('follows real speech start/end events and ignores late events after stopping', async () => {
    await flushPromises()
    vi.mocked(content.fetchSet).mockResolvedValueOnce({passages:[{...structuredClone(passage),transcript:'First sentence. Second sentence.'}]} as any)
    await wrapper.find('.lis-set-tab').trigger('click'); await flushPromises(); await button('显示原文与题干').trigger('click')
    const utterances: any[] = []
    vi.stubGlobal('SpeechSynthesisUtterance',class { text:string; constructor(text:string){this.text=text} })
    vi.stubGlobal('speechSynthesis',{speak:vi.fn(u=>utterances.push(u)),cancel:vi.fn()})
    const study=wrapper.findComponent({name:'ListeningStudy'})
    study.vm.$emit('follow'); await flushPromises(); expect(study.props('playback')).toBeNull()
    utterances[0].onstart(); await flushPromises(); expect(study.props('playback')).toEqual({start:0,end:15})
    utterances[0].onend(); await flushPromises(); expect(utterances).toHaveLength(2); expect(study.props('playback')).toBeNull()
    utterances[1].onstart(); await flushPromises(); expect(study.props('playback')).toEqual({start:16,end:32})
    study.vm.$emit('stop'); await flushPromises(); utterances[1].onstart(); utterances[1].onend(); await flushPromises()
    expect(study.props('playback')).toBeNull(); expect(study.props('following')).toBe(false); expect(utterances).toHaveLength(2)
  })
})

