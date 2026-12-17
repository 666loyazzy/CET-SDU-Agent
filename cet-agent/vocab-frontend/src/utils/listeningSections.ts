import type { Level, Section } from '@/api/listening'

export const listeningSections = {
  cet4: ['news', 'conversation', 'passage'],
  cet6: ['conversation', 'passage', 'recording']
} as const satisfies Record<Level, readonly Section[]>
