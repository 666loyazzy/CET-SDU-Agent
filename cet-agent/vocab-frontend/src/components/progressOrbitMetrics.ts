import type { ActivityPoint, ListSummaryDto, PracticeSessionDto } from '@/api/vocab'

export const ORBIT_SESSION_LIMIT = 10
export type PracticeModule = Exclude<PracticeSessionDto['module'], 'reading'>
export type OrbitSessionData = Record<PracticeModule, PracticeSessionDto[] | null>
export interface OrbitMetric {
  id: string
  label: string
  value: number | null
  unit: string
  ratio: number | null
  kind: 'coverage' | 'records'
  scope: string
  detail: string
  facts: { label: string; value: string }[]
  href: string
}

interface OrbitInput {
  book: 'cet4' | 'cet6'
  stats: { total_words: number; reviewed: number; mastered: number } | null
  lists: ListSummaryDto[] | null
  activity: ActivityPoint[] | null
  days: 7 | 30
  sessions: OrbitSessionData
}

function ratio(part: number | null, total: number | null): number | null {
  return part != null && total != null && total > 0 ? Math.max(0, Math.min(1, part / total)) : null
}

const count = (n: number | null | undefined) => n == null ? '—' : n.toLocaleString()
const appBase = import.meta.env.BASE_URL

export function buildOrbitMetrics(input: OrbitInput): OrbitMetric[] {
  const { book, stats, lists, activity, days, sessions } = input
  const bookLabel = book === 'cet6' ? 'CET-6' : 'CET-4'
  const touched = lists?.filter(list => list.reviewed > 0).length ?? null
  const activeDays = activity == null ? null : new Set(activity.filter(day => day.reviewed > 0).map(day => day.date)).size
  const attempts = activity?.reduce((sum, day) => sum + day.reviewed, 0) ?? null
  const metrics: OrbitMetric[] = [
    {
      id: 'vocabulary', label: '词汇覆盖', value: stats?.reviewed ?? null, unit: '词',
      ratio: ratio(stats?.reviewed ?? null, stats?.total_words ?? null), kind: 'coverage', scope: `${bookLabel} 当前词书`,
      detail: '复习过的不重复词数占当前词书的比例。',
      facts: [{ label: '词书总量', value: `${count(stats?.total_words)} 词` }, { label: '已掌握', value: `${count(stats?.mastered)} 词` }],
      href: `${appBase}#/typing`,
    },
    {
      id: 'lists', label: '词表覆盖', value: touched, unit: '组',
      ratio: ratio(touched, lists?.length ?? null), kind: 'coverage', scope: `${bookLabel} 当前词书`,
      detail: '至少复习过一个词的词表占全部词表的比例。',
      facts: [{ label: '全部词表', value: `${count(lists?.length)} 组` }, { label: '尚未开始', value: `${count(lists == null ? null : lists.length - (touched ?? 0))} 组` }],
      href: '#progress-heatmap',
    },
    {
      id: 'activity', label: '复习活跃', value: activeDays, unit: '天',
      ratio: ratio(activeDays, activity == null ? null : days), kind: 'coverage', scope: `${bookLabel} 最近 ${days} 天`,
      detail: '有词汇复习记录的天数占所选时间段的比例。',
      facts: [{ label: '复习次数', value: `${count(attempts)} 次` }, { label: '观察窗口', value: `${days} 天` }],
      href: '#progress-trend',
    },
  ]
  const labels: Record<PracticeModule, string> = { writing: '作文练习', listening: '听力练习', speaking: '口语练习' }
  for (const module of ['writing', 'listening', 'speaking'] as const) {
    const rows = sessions[module]?.filter(row => row.module === module).slice(0, ORBIT_SESSION_LIMIT) ?? null
    const scored = rows?.filter(row => row.score != null && Number.isFinite(row.score)) ?? []
    const lastScore = scored[0]?.score
    metrics.push({
      id: module, label: labels[module], value: rows?.length ?? null, unit: '条', ratio: null,
      kind: 'records', scope: `${bookLabel} 最近最多 ${ORBIT_SESSION_LIMIT} 条`,
      detail: '每个实心圆点对应一次练习。',
      facts: [
        { label: '有评分记录', value: rows == null ? '—' : `${scored.length} 条` },
        { label: '最近一次有评分', value: lastScore == null ? '暂无评分' : module === 'writing' ? `${lastScore} / 15` : `${Math.round(lastScore)}%` },
      ],
      href: `${appBase}#/${module}`,
    })
  }
  return metrics
}
