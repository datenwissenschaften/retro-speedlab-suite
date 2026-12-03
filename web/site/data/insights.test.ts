import { describe, expect, it } from 'vitest'
import { savedSinceFirstClears, shippedChanges, wonGames } from './insights'
import type { GameInsight } from './types'

const game = (won: boolean, saved: number | null, runs: number, deployed: number): GameInsight => ({
  game: 'game',
  title: 'Game',
  won,
  run_seconds: 100,
  record_seconds: won ? 100 : null,
  levels_cleared: 3,
  levels: 6,
  saved_since_first_clear_seconds: saved,
  costliest_level: 'Stage 2',
  costliest_frames: 1200,
  costliest_share: 0.25,
  hours_searched: 4,
  history_points: 10,
  last_change_at: null,
  lab_runs: runs,
  lab_deployed: deployed,
  lab_minutes: 30,
  saved_since_yesterday_seconds: null,
  computed_at: '2026-11-15T12:10:00Z',
})

describe('game insights', () => {
  it('adds up the insights without inventing missing numbers', () => {
    const games = [game(true, 12.5, 2, 1), game(false, null, 0, 0), game(true, 2.5, 4, 3)]
    expect(wonGames(games)).toBe(2)
    expect(savedSinceFirstClears(games)).toBe(15)
    expect(savedSinceFirstClears([game(false, null, 0, 0)])).toBeNull()
    expect(shippedChanges(games)).toBe(4)
  })
})
