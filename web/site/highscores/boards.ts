import { speedlabApi } from '@/services/speedlab'

export const ALL_TIME = 'all-time'

export const boardsOf = async (period: string) =>
  period === ALL_TIME ? speedlabApi.getHighscores() : (await speedlabApi.getSeason(period)).boards
