import { onBeforeUnmount, onMounted, ref } from 'vue'
import { type Arm, fixedRanking, type RankedItem, type Ranking } from '@shared/ranking'
import { getJson } from './liveApi'

export type StreamSurface = 'stream_scenes' | 'stream_clips'

export const ENGAGEMENT_REFRESH_MS = 600_000
export const ENGAGEMENT_TIMEOUT_MS = 3000
const ARMS: readonly string[] = ['fixed', 'adaptive', 'holdout']
const MIN_FACTOR = 0.5
const MAX_FACTOR = 1.5

const isArm = (value: unknown): value is Arm => typeof value === 'string' && ARMS.includes(value)

const isRankedItem = (value: unknown): value is RankedItem =>
  typeof value === 'object' &&
  value !== null &&
  'item' in value &&
  typeof value.item === 'string' &&
  'share' in value &&
  typeof value.share === 'number'

export const parseRanking = (body: unknown): Ranking => {
  if (typeof body !== 'object' || body === null || !('mode' in body) || !('reason' in body) || !('items' in body))
    throw new Error('A ranking needs a mode, a reason and items')
  const { mode, reason, items } = body
  if (!isArm(mode) || typeof reason !== 'string' || !Array.isArray(items) || !items.every(isRankedItem))
    throw new Error(`The ranking answer has an unknown shape: ${JSON.stringify(body)}`)
  return { mode, reason, items }
}

export const shareFactor = (ranking: Ranking, item: string) => {
  const ranked = ranking.items.find((entry) => entry.item === item)
  if (ranking.mode === 'fixed' || ranked === undefined) return 1
  return Math.min(MAX_FACTOR, Math.max(MIN_FACTOR, ranked.share * ranking.items.length))
}

const fetchRanking = async (surface: StreamSurface): Promise<Ranking> => {
  try {
    return parseRanking(await getJson<unknown>(`/engagement/rankings/${surface}`, ENGAGEMENT_TIMEOUT_MS))
  } catch (error) {
    console.info(`The ${surface} ranking is unavailable, the stream keeps its fixed order`, error)
    return fixedRanking('ranking unavailable')
  }
}

export const useRanking = (surface: StreamSurface) => {
  const ranking = ref<Ranking>(fixedRanking('ranking not loaded yet'))
  let timer: number | undefined
  const load = async () => {
    ranking.value = await fetchRanking(surface)
  }
  onMounted(() => {
    load()
    timer = window.setInterval(load, ENGAGEMENT_REFRESH_MS)
  })
  onBeforeUnmount(() => window.clearInterval(timer))
  return ranking
}
