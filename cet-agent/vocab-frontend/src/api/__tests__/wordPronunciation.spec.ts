import { afterEach, describe, expect, it, vi } from 'vitest'
import { wordPronunciationApi as api, wordTraceLabel } from '../wordPronunciation'
afterEach(() => {
  vi.unstubAllGlobals()
})
describe('word API contract', () => {
  it('submits the audio, exact word/book and explicit read confirmation', async () => {
    const fetcher = vi
      .fn()
      .mockResolvedValue(
        new Response(JSON.stringify({ id: 'p1', status: 'queued' }), { status: 202 })
      )
    vi.stubGlobal('fetch', fetcher)
    const signal = new AbortController().signal
    await api.submit(
      new Blob(['wav'], { type: 'audio/wav' }),
      'word.wav',
      'present',
      'cet6',
      signal
    )
    const [url, options] = fetcher.mock.calls[0]
    expect(url).toBe('/api/pronunciation/word-analyses')
    expect(options.signal).toBe(signal)
    expect(options.headers).toBeUndefined()
    expect(options.body.get('word')).toBe('present')
    expect(options.body.get('book')).toBe('cet6')
    expect(options.body.get('read_confirmed')).toBe('true')
    expect(options.body.get('file').name).toBe('word.wav')
  })
  it('encodes catalog query and supports an empty deletion response', async () => {
    const fetcher = vi
      .fn()
      .mockResolvedValueOnce(new Response('{}'))
      .mockResolvedValueOnce(new Response(null, { status: 204 }))
    vi.stubGlobal('fetch', fetcher)
    await api.catalog({ book: 'cet4', q: 'a & b', page: 2, page_size: 48, focus: 'difficult' })
    const url = new URL(fetcher.mock.calls[0][0], 'http://localhost')
    expect(url.searchParams.get('q')).toBe('a & b')
    expect(url.searchParams.get('page')).toBe('2')
    await expect(api.remove('p/1')).resolves.toBeUndefined()
    expect(fetcher.mock.calls[1][0]).toContain('p%2F1')
  })
  it('exposes backend errors and rejects nonaudio synthesis responses', async () => {
    vi.stubGlobal(
      'fetch',
      vi
        .fn()
        .mockResolvedValueOnce(
          new Response(JSON.stringify({ detail: '示范尚未就绪' }), { status: 422 })
        )
        .mockResolvedValueOnce(new Response('html', { headers: { 'Content-Type': 'text/html' } }))
    )
    await expect(api.word('word', 'cet4')).rejects.toThrow('示范尚未就绪')
    await expect(api.resynthesize('p1')).rejects.toThrow('示范音频未生成')
  })
  it('names each current backend stage', () => {
    for (const id of [
      'word.validate',
      'audio.decode',
      'audio.quality',
      'reference.decode',
      'reference.quality',
      'praat.extract',
      'text.align',
      'word.compare',
      'word.score',
      'chart.validate',
      'coach.evidence',
      'coach.generate',
      'coach.validate',
      'memory.update'
    ])
      expect(wordTraceLabel({ id, status: 'running' })).not.toBe('处理录音')
  })
})
