import { isAxiosError } from 'axios'
import { api } from '@shared/api'
import { fixedRanking, type Ranking } from '@shared/ranking'
import type { Surface, VisitVariants } from './types'
import { VISIT } from './visit'

const TIMEOUT_MS = 3000

const unavailable = (what: string, error: unknown) => {
  if (!isAxiosError(error)) throw error
  console.info(`${what} unavailable: ${error.message}`)
}

export const loadRanking = async (surface: Surface): Promise<Ranking> => {
  try {
    const path = `/engagement/rankings/${surface}/visits/${VISIT}`
    return (await api.get<Ranking>(path, { timeout: TIMEOUT_MS })).data
  } catch (error) {
    unavailable(`${surface} ranking`, error)
    return fixedRanking('ranking unavailable')
  }
}

export const loadVariants = async (): Promise<VisitVariants> => {
  try {
    return (await api.get<VisitVariants>(`/engagement/variants/visits/${VISIT}`, { timeout: TIMEOUT_MS })).data
  } catch (error) {
    unavailable('variants', error)
    return { variants: {} }
  }
}
