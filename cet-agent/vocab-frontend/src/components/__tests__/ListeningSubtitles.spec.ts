import { beforeEach, afterEach, describe, expect, it, vi } from 'vitest'
import { mount, flushPromises } from '@vue/test-utils'
import ListeningStudy from '../ListeningStudy.vue'
import { fetchListeningSubtitles } from '@/api/listeningSubtitles'
import { practiceRequest } from '@/api/listeningPractice'
import { splitTranscript, subtitleSentences, sentenceClip } from '@/utils/listeningSubtitles'
import type { PassageDto } from '@/api/listening'
vi.mock('@/api/listeningPractice', () => ({ practiceRequest: vi.fn().mockResolvedValue([]) }))
vi.mock('@/api/listeningSubtitles', () => ({ fetchListeningSubtitles: vi.fn() }))
const passage: PassageDto = { id:1,level:'cet4',set_no:1,section:'news',index_in_section:1,speakers:'dual',audio_start_sec:null,audio_end_sec:null,tags:[],questions:[],transcript:'M: Hello.\nW: Hello.' }
const translation = (p = passage) => ({ source:'exam' as const, passage_id:p.id, transcript_hash:'test',translation_source:'model' as const,cached:false,sentences:subtitleSentences(p.transcript).map((row,index) => ({id:index+1,start:row.start,end:row.end,en:row.text,zh:`你好${index+1}。`})) })
const wrappers: ReturnType<typeof mount>[] = []
const boot = () => { const w = mount(ListeningStudy,{props:{passage,enabled:true}}); wrappers.push(w); return w }
beforeEach(() => { vi.mocked(practiceRequest).mockResolvedValue([]) })
afterEach(() => { wrappers.splice(0).forEach(w => w.unmount()); vi.resetAllMocks() })
describe('listening subtitles', () => {
  it('preserves exact transcript and maps repeated sentences only with a complete ordered manifest', () => {
    expect(splitTranscript(passage.transcript).map(row => row.text).join('')).toBe(passage.transcript)
    const clips = [{index:1,text:'Hello.',kind:'transcript',url:'/one',filename:'1.mp3'},{index:2,text:'Hello.',kind:'transcript',url:'/two',filename:'2.mp3'}]
    const second = subtitleSentences(passage.transcript)[1]
    expect(sentenceClip({...passage,audio_segments:clips},second.start)?.url).toBe('/two')
    expect(sentenceClip({...passage,audio_segments:clips.slice(0,1)},second.start)).toBeUndefined()
    expect(sentenceClip(passage,second.start)).toBeUndefined()
  })
  it('requests Chinese only on click and reuses the loaded translation', async () => {
    vi.mocked(fetchListeningSubtitles).mockResolvedValue(translation())
    const w = boot(); await flushPromises(); expect(fetchListeningSubtitles).not.toHaveBeenCalled()
    const bilingual = () => w.findAll('button').find(b => b.text()==='中英对照')!
    await bilingual().trigger('click'); await flushPromises(); expect(w.findAll('.subtitle-translation').map(row=>row.text())).toEqual(['你好1。','你好2。'])
    await w.findAll('button').find(b=>b.text()==='英文')!.trigger('click'); await bilingual().trigger('click'); expect(fetchListeningSubtitles).toHaveBeenCalledTimes(1)
  })
  it('lights only the actual playing occurrence, clears on stop, and keeps word selection independent', async () => {
    const w = boot(); await flushPromises(); const rows=w.findAll('.transcript-sentence'); await rows[0].trigger('click'); expect(w.findAll('.playing')).toHaveLength(0)
    const second=subtitleSentences(passage.transcript)[1]; await w.setProps({playback:{start:second.start,end:second.end},playbackKind:'clip'})
    expect(rows[0].classes()).not.toContain('playing'); expect(rows[1].attributes('aria-current')).toBe('true'); expect(rows[0].classes()).toContain('selected')
    await w.setProps({playback:null}); expect(w.findAll('.playing')).toHaveLength(0)
  })
  it('rejects misaligned translations and aborts late responses after switching passages', async () => {
    vi.mocked(fetchListeningSubtitles).mockResolvedValueOnce({...translation(),sentences:[{...translation().sentences[0],en:'invented'}]})
    const w=boot(); await w.findAll('button').find(b=>b.text()==='中英对照')!.trigger('click'); await flushPromises(); expect(w.findAll('.subtitle-translation')).toHaveLength(0); expect(w.text()).toContain('译文与当前原文不匹配')
    let resolve!: (value: ReturnType<typeof translation>) => void
    vi.mocked(fetchListeningSubtitles).mockReturnValueOnce(new Promise(done=>{resolve=done}))
    await w.findAll('button').find(b=>b.text()==='重试译文')!.trigger('click'); const signal=vi.mocked(fetchListeningSubtitles).mock.lastCall?.[2]
    await w.setProps({passage:{...passage,id:2,transcript:'New text.'}}); expect(signal?.aborted).toBe(true); resolve(translation()); await flushPromises(); expect(w.text()).not.toContain('你好1。')
  })
  it('starts follow mode from the selected sentence and offers a stop action', async () => {
    const w=boot(); const second=subtitleSentences(passage.transcript)[1]; await w.findAll('.transcript-sentence')[1].trigger('click')
    await w.findAll('button').find(b=>b.text()==='逐句跟听')!.trigger('click'); expect(w.emitted('follow')?.[0]).toEqual([second.start])
    await w.setProps({following:true}); await w.findAll('button').find(b=>b.text()==='停止跟听')!.trigger('click'); expect(w.emitted('stop')).toHaveLength(1)
  })
})

