// 口语模式端点客户端. Vite proxy → cet-agent 后端 :8000
// /free 和 /practice 走 SSE (POST 请求 + text/event-stream 响应), 走 fetch + ReadableStream 手拆 —
// EventSource 只支持 GET, 用不上.

export type SpeakingLevel = 'cet4' | 'cet6'
export type SpeakingCharacter = 'luna' | 'taffy' | 'nailong' | 'local'
// A visual partner can use the generic conversation API while keeping its own history.
export type SpeakingPartner = SpeakingCharacter | 'expressions'
export type SpeakingRole = 'user' | 'assistant'

export interface HistoryEntry {
  role: SpeakingRole
  content: string
}

export interface Topic {
  id: string
  title: string
  scene: string
  role_desc: string
}

export type SpeakingStreamEvent =
  | { type: 'meta'; emotion: string; gesture: string | null }
  | { type: 'text'; delta: string }
  | { type: 'done' }
  | { type: 'error'; message: string }

export async function listTopics(): Promise<Topic[]> {
  const r = await fetch('/api/speaking/topics')
  if (!r.ok) throw new Error(`topics ${r.status}: ${await r.text()}`)
  return r.json()
}

export async function getOpening(
  topicId: string, level: SpeakingLevel, character: SpeakingCharacter = 'luna', signal?: AbortSignal,
): Promise<string> {
  const r = await fetch('/api/speaking/opening', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ topic_id: topicId, level, character }),
    signal,
  })
  if (!r.ok) throw new Error(`opening ${r.status}: ${await r.text()}`)
  const data = (await r.json()) as { reply: string }
  return data.reply
}

async function* parseSse(resp: Response): AsyncGenerator<SpeakingStreamEvent> {
  if (!resp.ok) throw new Error(`stream ${resp.status}: ${await resp.text()}`)
  if (!resp.body) throw new Error('stream: no response body')
  const reader = resp.body.getReader()
  const decoder = new TextDecoder('utf-8')
  let buf = ''
  try {
    while (true) {
      const { value, done } = await reader.read()
      if (done) break
      buf += decoder.decode(value, { stream: true })
      // SSE frame separator: \n\n. 有可能后端 \r\n 也塞进来, 一并归一化.
      buf = buf.replace(/\r\n/g, '\n')
      let idx: number
      while ((idx = buf.indexOf('\n\n')) >= 0) {
        const block = buf.slice(0, idx)
        buf = buf.slice(idx + 2)
        let evType = 'text'
        let dataStr = ''
        for (const line of block.split('\n')) {
          if (line.startsWith('event:')) evType = line.slice(6).trim()
          else if (line.startsWith('data:')) dataStr += line.slice(5).trim()
        }
        if (!dataStr) continue
        let payload: Record<string, unknown> = {}
        try {
          payload = JSON.parse(dataStr)
        } catch (e) {
          console.warn('SSE JSON parse fail', dataStr, e)
          continue
        }
        yield { type: evType, ...payload } as SpeakingStreamEvent
      }
    }
  } finally {
    reader.releaseLock()
  }
}

export function streamFreeTurn(
  transcript: string,
  history: HistoryEntry[],
  level: SpeakingLevel = 'cet4',
  character: SpeakingCharacter = 'luna',
  signal?: AbortSignal,
): AsyncGenerator<SpeakingStreamEvent> {
  return (async function* () {
    const r = await fetch('/api/speaking/free', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Accept: 'text/event-stream' },
      body: JSON.stringify({ transcript, history, level, character }),
      signal,
    })
    yield* parseSse(r)
  })()
}

export function streamPracticeTurn(
  topicId: string,
  level: SpeakingLevel,
  transcript: string,
  history: HistoryEntry[],
  turnNo: number,
  character: SpeakingCharacter = 'luna',
  signal?: AbortSignal,
): AsyncGenerator<SpeakingStreamEvent> {
  return (async function* () {
    const r = await fetch('/api/speaking/practice', {
      method: 'POST',
      signal,
      headers: { 'Content-Type': 'application/json', Accept: 'text/event-stream' },
      body: JSON.stringify({
        topic_id: topicId,
        level,
        transcript,
        history,
        turn_no: turnNo,
        character,
      }),
    })
    yield* parseSse(r)
  })()
}
