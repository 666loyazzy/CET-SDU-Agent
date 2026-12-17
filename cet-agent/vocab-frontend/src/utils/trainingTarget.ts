import { inject } from 'vue'
import { routeLocationKey } from 'vue-router'

// Snapshot once when the workspace opens. A later KeepAlive activation must not
// overwrite an unfinished exercise merely because a query string was retained.
export function trainingQuery() {
  const route = inject(routeLocationKey, null)
  return new URLSearchParams(Object.entries(route?.query ?? {}).flatMap(([k, v]) =>
    typeof v === 'string' ? [[k, v]] : []))
}

export function activityKey() {
  return globalThis.crypto?.randomUUID?.() ?? Date.now().toString(36) + '-' + Math.random().toString(36).slice(2)
}

export async function freshMaterial(level: string, module: 'reading' | 'listening', type?: string | null) {
  const query = new URLSearchParams({ level, module })
  if (type) query.set('type', type)
  const response = await fetch('/api/progress/fresh?' + query)
  if (!response.ok) throw new Error('未能读取新材料，请手动选择练习。')
  const row = await response.json()
  if (!Number.isSafeInteger(row?.material_id) || row.material_id < 1 ||
      (row.source !== 'exam' && row.source !== 'ai')) {
    throw new Error('暂无符合条件的新材料，可手动选择其他练习。')
  }
  return row as { material_id: number; source: 'exam' | 'ai' }
}
