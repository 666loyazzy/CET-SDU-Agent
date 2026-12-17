import { motionAllowed } from '@/composables/studyMotion'
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import TypingEffects from '@/components/TypingEffects.vue'
import { createTypingSound, type TypingFeedbackKind } from '@/utils/typingSound'

const motionKey = 'cet-agent-typing-effects'
const soundKey = 'cet-agent-typing-sound'

function readPreference(key: string) {
  try { return localStorage.getItem(key) !== 'off' } catch { return true }
}

function writePreference(key: string, enabled: boolean) {
  try { localStorage.setItem(key, enabled ? 'on' : 'off') } catch { /* Keep the session preference. */ }
}

export function useTypingFeedback<T extends { kind: TypingFeedbackKind }>() {
  const typingEffects = ref<InstanceType<typeof TypingEffects> | null>(null)
  const effectsEnabled = ref(readPreference(motionKey))
  const soundEnabled = ref(readPreference(soundKey))
  const reducedMotion = ref(false)
  const motionActive = computed(() => effectsEnabled.value && !reducedMotion.value && motionAllowed.value)
  const feedback = ref<(T & { id: number }) | null>(null)
  const sound = createTypingSound()
  let sequence = 0
  let timer: ReturnType<typeof setTimeout> | undefined
  let motionQuery: MediaQueryList | undefined

  function clearTypingFeedback() {
    clearTimeout(timer)
    feedback.value = null
    typingEffects.value?.clear()
  }

  function updateMotionPreference() {
    reducedMotion.value = motionQuery?.matches ?? false
  }

  function toggleTypingEffects() {
    effectsEnabled.value = !effectsEnabled.value
    writePreference(motionKey, effectsEnabled.value)
  }

  function toggleTypingSound() {
    soundEnabled.value = !soundEnabled.value
    writePreference(soundKey, soundEnabled.value)
    if (soundEnabled.value) void sound.play('correct')
    else sound.stop()
  }

  function showFeedback(
    event: T,
    targets: readonly (HTMLElement | null | undefined)[],
    completionTarget?: HTMLElement | null,
  ) {
    clearTimeout(timer)
    feedback.value = { ...event, id: ++sequence }
    const { kind } = event
    if (motionActive.value) {
      for (const target of targets) {
        if (target) typingEffects.value?.burst(target, kind === 'wrong' ? 'wrong' : 'correct')
      }
      if (kind === 'complete') typingEffects.value?.burst(completionTarget ?? null, 'complete')
    }
    if (soundEnabled.value) void sound.play(kind)
    timer = setTimeout(() => { feedback.value = null }, kind === 'complete' ? 780 : 280)
  }

  function onVisibilityChange() {
    clearTypingFeedback()
    if (document.hidden) sound.stop()
  }

  watch(motionActive, clearTypingFeedback, { flush: 'post' })
  onMounted(() => {
    motionQuery = window.matchMedia?.('(prefers-reduced-motion: reduce)')
    updateMotionPreference()
    motionQuery?.addEventListener('change', updateMotionPreference)
    document.addEventListener('visibilitychange', onVisibilityChange)
  })
  onUnmounted(() => {
    motionQuery?.removeEventListener('change', updateMotionPreference)
    document.removeEventListener('visibilitychange', onVisibilityChange)
    clearTypingFeedback()
    sound.dispose()
  })

  return {
    typingEffects,
    effectsEnabled,
    soundEnabled,
    reducedMotion,
    motionActive,
    feedback,
    toggleTypingEffects,
    toggleTypingSound,
    showFeedback,
    clearTypingFeedback,
  }
}
