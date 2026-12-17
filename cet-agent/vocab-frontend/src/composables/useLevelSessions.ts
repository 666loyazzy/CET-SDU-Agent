import { computed, reactive, ref } from 'vue'
import { currentLevel, type CetLevel } from './vocabSession'

// Each page owns at most two sessions. Capture current.value before awaiting
// a request so a late response always lands in the session that sent it.
export function useLevelSessions<T extends object>(create: (level: CetLevel) => T) {
  const level = ref(currentLevel())
  const sessions = reactive({ 'CET-4': create('CET-4'), 'CET-6': create('CET-6') })
  const current = computed(() => sessions[level.value])
  return { level, current }
}
