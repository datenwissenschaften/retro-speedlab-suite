import { describe, expect, it, vi } from 'vitest'
import type { Board } from '@shared/highscores'
import { ALL_TIME, boardsOf } from './boards'

const ALL_TIME_BOARDS = [{ game: 'blinkwisp' }] as Board[]
const SEASON_BOARDS = [{ game: 'drumfort' }] as Board[]

vi.mock('@/services/speedlab', () => ({
  speedlabApi: {
    getHighscores: async () => ALL_TIME_BOARDS,
    getSeason: async (season: string) => ({ season, starts: '', ends: '', boards: SEASON_BOARDS }),
  },
}))

describe('Feature: one picker for every board', () => {
  it.each([
    { period: ALL_TIME, shown: ALL_TIME_BOARDS },
    { period: '2026-12', shown: SEASON_BOARDS },
  ])('Given the picker on $period, when the boards load, then that period is shown', async ({ period, shown }) => {
    expect(await boardsOf(period)).toBe(shown)
  })
})
