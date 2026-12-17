export type Variant = {
  lines: string[]
  options: string[]
  answer: number[]
  hint: string
  why: string
  words: Record<string, string>
}
export type Stage = {
  title: string
  task: string
  speaker: string
  mode: 'read' | 'listen'
  kind: 'pick' | 'order' | 'multi'
  cet4: Variant
  cet6: Variant
}
export type Adventure = {
  id: string
  title: string
  role: string
  intro: string
  ending: string
  difficulty: 1 | 2 | 3
  stages: Stage[]
}
