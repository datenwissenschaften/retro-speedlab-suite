import { isAxiosError } from 'axios'
import { api } from '@shared/api'
import type { GameSpeedrun, Speedrun } from '@shared/types'
import type { LabGame } from '@/games/types'
import type { Board, Challenge, Daily, RaceHour } from '@shared/highscores'
import type { Season } from '@/highscores/types'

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

export const speedlabApi = {
  getSpeedrun: () => getLive<Speedrun>('/live/speedrun'),
  getGames: () => get<LabGame[]>('/games'),
  getGameSpeedrun: (game: string) => getLive<GameSpeedrun>(`/games/${game}/speedrun`),
  getHighscores: () => get<Board[]>('/highscores'),
  getSeasons: () => get<string[]>('/seasons'),
  getSeason: (season: string) => get<Season>(`/seasons/${season}`),
  getThemes: () => get<string[]>('/seasons/themes'),
  getChallenge: () => get<Challenge>('/challenge'),
  getDaily: () => getLive<Daily>('/daily'),
  getRaceHour: () => getLive<RaceHour>('/race-hour'),
}
