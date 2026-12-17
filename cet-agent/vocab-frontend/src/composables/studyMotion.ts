import { computed, ref } from 'vue'

const preference = ref(true)
try {
  preference.value = localStorage.getItem('cet-motion') !== 'off'
} catch {}
const system = window.matchMedia?.('(prefers-reduced-motion: reduce)')
const reduced = ref(!!system?.matches)
export const motionAllowed = computed(() => preference.value && !reduced.value)
export const systemReduced = computed(() => reduced.value)

function apply() {
  document.documentElement.dataset.studyMotion = motionAllowed.value ? 'on' : 'off'
}
export function toggleMotion() {
  preference.value = !preference.value
  apply()
  try {
    localStorage.setItem('cet-motion', preference.value ? 'on' : 'off')
  } catch {}
}
function sync() {
  reduced.value = !!system?.matches
  apply()
}
system?.addEventListener('change', sync)
if (import.meta.hot) import.meta.hot.dispose(() => system?.removeEventListener('change', sync))
apply()
