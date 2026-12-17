export type Protocol = 'openai' | 'anthropic' | 'dashscope' | 'minimax' | 'edge' | 'embeddings'

export interface SpeechOptions {
  speaking_speed: number
  listening_female: string
  listening_male: string
  cet6_alt_male?: string | null
  narrator: string
  cet4_speed: number
  cet6_speed: number
  narrator_speed: number
}

export interface Channel {
  id: string
  title: string
  description: string
  source: 'custom' | 'inherited' | 'environment' | 'default'
  configured: boolean
  has_key: boolean
  protocol: Protocol
  protocols: Protocol[]
  base_url: string
  model: string
  voice: string
  male_voice: string
  speech?: SpeechOptions
  testable: boolean
}

export interface ModelSettings {
  revision: string
  channels: Channel[]
  embedding_dim: number
}

export interface ModelUpdate {
  revision: string
  protocol: Protocol
  base_url: string
  model: string
  api_key?: string
  voice?: string
  male_voice?: string
  speech?: SpeechOptions
}

async function request<T>(path: string, method: string, body?: ModelUpdate, signal?: AbortSignal): Promise<T> {
  let response: Response
  try {
    response = await fetch('/api/settings/models' + path, {
      method,
      signal,
      cache: 'no-store',
      mode: 'same-origin',
      redirect: 'error',
      headers: { 'X-CET-Settings': '1', ...(body && { 'Content-Type': 'application/json' }) },
      ...(body && { body: JSON.stringify(body) })
    })
  } catch {
    throw new Error('无法连接应用服务，请检查网络后重试。')
  }
  if (response.ok && signal && response.headers.get('content-type')?.startsWith('audio/')) {
    return await response.blob() as T
  }
  const data = await response.json().catch(() => null)
  if (!response.ok || !data) {
    const detail = typeof data?.detail === 'string' ? data.detail : '请求失败，请稍后重试。'
    throw new Error(body?.api_key ? detail.replaceAll(body.api_key, '***') : detail)
  }
  return data
}

export const modelSettings = {
  preview: (role: string, body: ModelUpdate, signal: AbortSignal) =>
    request<Blob>('/tts/preview/' + encodeURIComponent(role), 'POST', body, signal),
  get: () => request<ModelSettings>('', 'GET'),
  list: (id: string, body: ModelUpdate) =>
    request<{ models: string[] }>('/' + encodeURIComponent(id) + '/list', 'POST', body),
  save: (id: string, body: ModelUpdate) =>
    request<ModelSettings>('/' + encodeURIComponent(id), 'PUT', body),
  reset: (id: string, revision: string) =>
    request<ModelSettings>('/' + encodeURIComponent(id) + '?revision=' + encodeURIComponent(revision), 'DELETE'),
  test: (id: string, body: ModelUpdate) =>
    request<{ message: string }>('/' + encodeURIComponent(id) + '/test', 'POST', body)
}
