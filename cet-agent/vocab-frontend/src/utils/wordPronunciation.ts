import type { Exercise } from '@/api/pronunciation'

export type PronunciationWord = { en: string; zh: string }
export type RecordingState = 'idle' | 'requesting' | 'recording' | 'stopping'

// A phrase must not accidentally become an arbitrary-word assessment request.
export function singleWord(value: string): string {
  const word = value.trim().replace(/’/g, "'")
  return /^[a-z]+(?:[-'][a-z]+)*$/i.test(word) ? word : ''
}

export function matchingWordExercises(exercises: Exercise[], word: string): Exercise[] {
  const normalized = singleWord(word).toLowerCase()
  return normalized
    ? exercises.filter(
        (item) => item.kind === 'word_stress' && item.text.trim().toLowerCase() === normalized
      )
    : []
}

export function recordingLabel(state: RecordingState, hasRecording: boolean, error = ''): string {
  if (state === 'requesting') return '等待麦克风授权'
  if (state === 'recording') return '正在录音，读完后点击停止'
  if (state === 'stopping') return '正在收取录音'
  if (error) return '录音未完成，请重试'
  return hasRecording ? '录音已就绪，回听比较' : '点击麦克风，读出这个单词'
}
