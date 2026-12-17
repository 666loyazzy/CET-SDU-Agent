import { orchard } from './orchard'
import { rail } from './rail'
import { inn } from './inn'
import { reef } from './reef'
import { cinema } from './cinema'
import { forest } from './forest'
import { museum } from './museum'
import { orbit } from './orbit'
import { news } from './news'
import { clockwork } from './clockwork'
import type { Adventure } from './types'

export const library: Adventure[] = [
  inn,
  rail,
  orchard,
  reef,
  cinema,
  forest,
  museum,
  news,
  orbit,
  clockwork
]
export const difficulties = ['全部', '轻松', '进阶', '挑战'] as const
export const settings: Record<string, { prize: string; color: string }> = {
  inn: {
    prize: '云端房卡',
    color: '#ad4339'
  },
  rail: {
    prize: '银雪车票',
    color: '#24547b'
  },
  orchard: {
    prize: '丰收果篮',
    color: '#9a4b22'
  },
  reef: {
    prize: '珊瑚镜头',
    color: '#0a6c78'
  },
  cinema: {
    prize: '金色胶卷',
    color: '#804072'
  },
  forest: {
    prize: '青羽印章',
    color: '#2c6441'
  },
  museum: {
    prize: '月光展签',
    color: '#64529b'
  },
  news: {
    prize: '午夜话筒',
    color: '#a03847'
  },
  orbit: {
    prize: '星尘邮票',
    color: '#36589b'
  },
  clockwork: {
    prize: '时间齿轮',
    color: '#925215'
  }
}
export function lookupGame(id: string) {
  return library.find((game) => game.id === id)
}
