import type { SpeakingLevel } from '@/api/speaking'
import catalog from './shadowingClips.json'

export interface ShadowingCue {
  id: string
  startMs: number
  endMs: number
  speaker: string
  english: string
  chinese: string
  tip?: string
}

export interface ShadowingClip {
  id: string
  level: SpeakingLevel
  medium: 'live-action' | 'animation'
  difficulty: 'beginner' | 'intermediate' | 'advanced'
  title: string
  film: string
  category: string
  description: string
  durationMs: number
  video: string
  poster: string
  cues: readonly ShadowingCue[]
  source: { page: string; credit: string; license: string; licenseUrl: string; excerpt: string }
}

export const shadowingClips: readonly ShadowingClip[] = catalog as ShadowingClip[]
export const shadowingAsset = (file: string) => `${import.meta.env.BASE_URL}shadowing/${file}`
