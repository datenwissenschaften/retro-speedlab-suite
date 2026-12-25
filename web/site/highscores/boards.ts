import { speedlabApi } from '@/services/speedlab'
import type { Credit } from './types'
import type { Board } from '@shared/highscores'

export const ALL_TIME = 'all-time'

interface PeriodBoards {
  boards: Board[]
  champion: Credit | null
}

export const boardsOf = async (period: string): Promise<PeriodBoards> => {
  if (period === ALL_TIME) return { boards: await speedlabApi.getHighscores(), champion: null }
  const { boards, champion } = await speedlabApi.getSeason(period)
  return { boards, champion }
}
