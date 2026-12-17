export interface SubtitleTranslation {
  id: number
  start: number
  end: number
  en: string
  zh: string
}
export interface SubtitleResponse {
  source: 'exam' | 'ai'
  passage_id: number
  transcript_hash: string
  translation_source: 'model'
  cached: boolean
  sentences: SubtitleTranslation[]
}
export async function fetchListeningSubtitles(source: 'exam' | 'ai', passageId: number, signal?: AbortSignal): Promise<SubtitleResponse> {
  const response = await fetch('/api/listening/subtitles', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ source, passage_id: passageId }), signal,
  })
  if (!response.ok) {
    let error = '中文译文暂未生成，请稍后重试。'
    try { const body = await response.json(); if (typeof body.detail === 'string') error = body.detail } catch { /* Keep the readable fallback. */ }
    throw new Error(error)
  }
  return response.json()
}
