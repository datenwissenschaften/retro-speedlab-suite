import { isAxiosError } from 'axios'
import { api } from '@shared/api'
import type { Report } from '@/types/domain'
import type { GameSpeedrun, Speedrun } from '@shared/types'
import type { Learned } from '@/learned/types'
import type { LabRunSummary } from '@shared/types'
import type { LabInsight, LabRun } from '@/lab/types'
import type { LabGame } from '@/games/types'
import type { DevlogSource } from '@/lab/devlog'
import type { TrackerRow } from '@/games/tracker'
import type { Board, Challenge, Daily, RaceHour } from '@shared/highscores'
import type { Season } from '@/highscores/types'
import type { GameInsightDetail, Insights, LivePulse } from '@/data/types'
import type { LabExperiment } from '@shared/experiments'
import type { Platform } from '@shared/lake'
import type { HumanDropoff, HumansVsAi, Mining } from '@/mining/types'
import type { SearchTurns, Training } from '@/search/types'

const NOT_FOUND = 404

const get = async <T>(path: string): Promise<T> => (await api.get<T>(path)).data

const getLive = async <T>(path: string): Promise<T | null> => {
  try {
    return await get<T>(path)
  } catch (error) {
    if (isAxiosError(error) && error.response?.status === NOT_FOUND) return null
    throw error
  }
}

const getGames = () => get<LabGame[]>('/games')
const getGameLabRuns = (game: string) => get<LabRunSummary[]>(`/games/${game}/lab-runs`)

const getDevlogSources = async (): Promise<DevlogSource[]> =>
  Promise.all(
    (await getGames()).map(async (game) => ({
      game,
      runs: await getGameLabRuns(game.slug),
      reports: await get<Report[]>(`/games/${game.slug}/reports`),
    })),
  )

const getTrackerRows = async (): Promise<TrackerRow[]> =>
  Promise.all(
    (await getGames()).map(async (game) => ({
      game,
      speedrun: await getLive<GameSpeedrun>(`/games/${game.slug}/speedrun`),
      latestRun: (await getGameLabRuns(game.slug))[0] ?? null,
    })),
  )

export const speedlabApi = {
  getDevlogSources,
  getTrackerRows,
  getSpeedrun: () => getLive<Speedrun>('/live/speedrun'),
  getLabRun: (game: string, stamp: string) => get<LabRun>(`/lab-runs/${game}/${stamp}`),
  getGames,
  getGameSpeedrun: (game: string) => getLive<GameSpeedrun>(`/games/${game}/speedrun`),
  getGameKnowledge: (game: string) => getLive<Learned>(`/games/${game}/knowledge`),
  getGameLabRuns,
  getGameReports: (game: string) => get<Report[]>(`/games/${game}/reports`),
  getGameInsight: (game: string) => get<LabInsight>(`/games/${game}/lab-runs/insight`),
  getHighscores: () => get<Board[]>('/highscores'),
  getSeasons: () => get<string[]>('/seasons'),
  getSeason: (season: string) => get<Season>(`/seasons/${season}`),
  getChallenge: () => get<Challenge>('/challenge'),
  getDaily: () => getLive<Daily>('/daily'),
  getRaceHour: () => getLive<RaceHour>('/race-hour'),
  getPlatform: () => get<Platform>('/lakehouse/platform'),
  getLakehouse: () => get<Insights>('/lakehouse/insights'),
  getGameLakehouse: (game: string) => getLive<GameInsightDetail>(`/lakehouse/insights/${game}`),
  getLivePulse: () => get<LivePulse>('/lakehouse/live'),
  getGameExperiments: (game: string) => get<LabExperiment[]>(`/lakehouse/experiments/${game}`),
  getGameMining: (game: string) => get<Mining>(`/lakehouse/mining/${game}`),
  getGameHumans: (game: string) => get<HumansVsAi>(`/lakehouse/humans/${game}`),
  getGameDropoff: (game: string) => get<HumanDropoff>(`/lakehouse/dropoff/${game}`),
  getGameSearchTurns: (game: string) => get<SearchTurns>(`/lakehouse/turns/${game}`),
  getGameTraining: (game: string) => get<Training>(`/lakehouse/training/${game}`),
}
