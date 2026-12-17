// LLM 输出 → 数字人表情的两层映射, 结构仿照 AAAAGENT contracts/presentation.ts
//
// 层 1: 白名单常量. LLM 只被允许挑其中之一 (在 prompt 里明确列出)
// 层 2: 归一化 + 到具体 exp3 名的挑选. 未知 emotion 静默 fallback 到 neutral,
//        避免 LLM 拼写变体让 UI 显示空白
//
// 目的: 前端拿到 {emotion, gesture} 只调 setExpressionIntent 就能出对的 exp3.
//       换模型只改 EMOTION_TO_EXP / GESTURE_TO_EXP 两张表, 上层不动.

export const PRESENTATION_EMOTIONS = ['neutral', 'happy', 'sad', 'warm', 'angry', 'surprised'] as const
export type PresentationEmotion = (typeof PRESENTATION_EMOTIONS)[number]

export const PRESENTATION_GESTURES = ['heart', 'comfort', 'hold_star', 'lean', 'pray'] as const
export type PresentationGesture = (typeof PRESENTATION_GESTURES)[number]

export interface ExpressionIntent {
  emotion: string
  gesture?: string | null
  intensity?: number
}

// LLM 可能吐中/英/近义词, 统一归到 6 类
const EMOTION_ALIAS: Readonly<Record<string, PresentationEmotion>> = {
  neutral: 'neutral', calm: 'neutral', 中性: 'neutral', 平静: 'neutral', 自然: 'neutral',
  happy: 'happy', joyful: 'happy', excited: 'happy', admiration: 'happy',
  开心: 'happy', 高兴: 'happy', 快乐: 'happy', 兴奋: 'happy',
  sad: 'sad', sadness: 'sad', 悲伤: 'sad', 难过: 'sad', 伤心: 'sad',
  warm: 'warm', tender: 'warm', comforting: 'warm',
  温柔: 'warm', 温暖: 'warm', 安慰: 'warm', 关切: 'warm', 害羞: 'warm', 娇羞: 'warm',
  angry: 'angry', mad: 'angry', 生气: 'angry', 愤怒: 'angry',
  surprised: 'surprised', shocked: 'surprised', 惊讶: 'surprised', 惊喜: 'surprised', 震惊: 'surprised',
}

const GESTURE_ALIAS: Readonly<Record<string, PresentationGesture>> = {
  heart: 'heart', 比心: 'heart',
  comfort: 'comfort', hand_on_chest: 'comfort', 捂胸口: 'comfort',
  hold_star: 'hold_star', 手捧星: 'hold_star',
  lean: 'lean', nod: 'lean', 前倾: 'lean',
  pray: 'pray', prayer: 'pray', 祈祷: 'pray',
}

// 6 类 emotion → 星月水母 exp3 名的候选池. 每次挑选随机从池里挑一个,
// 让重复触发同一 emotion 也有变化. null 表示"不挂任何表情" (走默认脸).
// neutral 池主要是 null (走默认), 少量概率出 捂胸口 增加一点日常小动作.
const EMOTION_TO_EXP_POOL: Readonly<Record<PresentationEmotion, readonly (string | null)[]>> = {
  neutral: [null, null, null, null, '捂胸口'], // 20% 概率捂胸口
  happy: ['星星眼', '手捧星'],
  sad: ['哭哭'],
  warm: ['脸红', '祈祷', '比心'],
  angry: ['生气'],
  surprised: ['眩晕', '脸黑'],
}

// 5 类 gesture → 星月水母 exp3. gesture 是加在 emotion 上的手部动作
const GESTURE_TO_EXP: Readonly<Record<PresentationGesture, string>> = {
  heart: '比心',
  comfort: '捂胸口',
  hold_star: '手捧星',
  lean: '前倾',
  pray: '祈祷',
}

export interface NormalizedIntent {
  emotion: PresentationEmotion
  gesture: PresentationGesture | null
  intensity: number
}

export function normalizeIntent(raw: ExpressionIntent): NormalizedIntent {
  const emotionKey = (raw.emotion ?? '').trim().toLowerCase()
  const gestureKey = (raw.gesture ?? '').trim().toLowerCase()
  return {
    emotion: EMOTION_ALIAS[emotionKey] ?? 'neutral',
    gesture: GESTURE_ALIAS[gestureKey] ?? null,
    intensity: Number.isFinite(raw.intensity) ? Math.max(0, Math.min(1, raw.intensity!)) : 0.5,
  }
}

/**
 * 从归一化 intent 挑一个 exp3 名. 优先 gesture (手部动作更直观), 无 gesture 时从 emotion 池随机挑.
 * 返回 null 表示应清空表情 (neutral 默认).
 */
export function pickExpressionName(intent: NormalizedIntent): string | null {
  if (intent.gesture) return GESTURE_TO_EXP[intent.gesture]
  const pool = EMOTION_TO_EXP_POOL[intent.emotion]
  if (!pool || pool.length === 0) return null
  return pool[Math.floor(Math.random() * pool.length)] ?? null
}

// 30s 无输入待机时的随机表情池, 供 viewer 的 away 定时器使用
export const AWAY_EXPRESSIONS = ['白眼', 'ZZZ', '生气'] as const
