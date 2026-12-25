import { describe, expect, it, vi } from 'vitest'
import type { Board } from '@shared/highscores'
import { ALL_TIME, boardsOf } from './boards'

const ALL_TIME_BOARDS = [{ game: 'blinkwisp' }] as Board[]
const SEASON_BOARDS = [{ game: 'drumfort' }] as Board[]
const CHAMPION = { name: 'Speedy', won: 2, boards: 24, theme: null }

vi.mock('@/services/speedlab', () => ({
  speedlabApi: {
    getHighscores: async () => ALL_TIME_BOARDS,
    getSeason: async (season: string) => ({
      season,
      starts: '',
      ends: '',
      boards: SEASON_BOARDS,
      champion: CHAMPION,
    }),
  },
}))

describe('Feature: one picker for every board', () => {
  it.each([
    { period: ALL_TIME, shown: { boards: ALL_TIME_BOARDS, champion: null } },
    { period: '2026-12', shown: { boards: SEASON_BOARDS, champion: CHAMPION } },
  ])(
    'Given the picker on $period, when the boards load, then that period and its champion are shown',
    async ({ period, shown }) => {
      expect(await boardsOf(period)).toEqual(shown)
    },
  )
})
