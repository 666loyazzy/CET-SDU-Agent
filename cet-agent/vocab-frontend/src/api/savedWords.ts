export type SavedWordLevel = 'cet4' | 'cet6'
export type SavedWordModule = 'listening' | 'reading' | 'manual'

export interface SharedSavedWord {
  id: number
  word: string
  meaning: string
  example: string
  example_translation: string
  level: SavedWordLevel
  source_module: SavedWordModule
  source_type: 'exam' | 'ai' | 'manual'
  source_id: number
  stage: number
  next_due_at: string
  word_id: number | null
}

export interface SaveSharedWordInput {
  level: SavedWordLevel
  word: string
  meaning: string
  example: string
  example_translation?: string
  source_module: SavedWordModule
  source_type: 'exam' | 'ai' | 'manual'
  source_id: number
  attempt_id?: string
}

export interface SavedWordStory {
  title: string
  theme: string
  theme_label: string
  story: string
  used_words: string[]
  word_count: number
  generation_source: 'ai' | 'quick_fallback'
}

async function json<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const payload = await response.json().catch(() => null)
    throw new Error(typeof payload?.detail === 'string' ? payload.detail : '操作失败，请稍后重试')
  }
  return response.json() as Promise<T>
}

export async function fetchSavedWords(
  level: SavedWordLevel,
  sourceModule?: SavedWordModule,
): Promise<SharedSavedWord[]> {
  const query = new URLSearchParams({ level })
  if (sourceModule) query.set('source_module', sourceModule)
  return json(await fetch(`/api/saved-words?${query}`))
}

export async function saveSharedWord(
  input: SaveSharedWordInput,
): Promise<SharedSavedWord & { already_saved: boolean }> {
  return json(await fetch('/api/saved-words', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(input),
  }))
}

export async function reviewSavedWord(
  id: number,
  remembered: boolean,
): Promise<SharedSavedWord> {
  return json(await fetch(`/api/saved-words/${id}/review`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ remembered }),
  }))
}

export async function deleteSavedWord(id: number): Promise<void> {
  const response = await fetch(`/api/saved-words/${id}`, { method: 'DELETE' })
  if (!response.ok) {
    const payload = await response.json().catch(() => null)
    throw new Error(typeof payload?.detail === 'string' ? payload.detail : '删除生词失败，请稍后重试')
  }
}

export async function generateSavedWordStory(input: {
  level: SavedWordLevel
  word_ids: number[]
}): Promise<SavedWordStory> {
  return json(await fetch('/api/saved-words/story', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(input),
  }))
}
