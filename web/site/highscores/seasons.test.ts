import { describe, expect, it } from 'vitest'
import { challengeLeader, championLine, seasonLabel, winnerLine } from './seasons'
import type { Board, BoardEntry, Challenge } from '@shared/highscores'

const entry = (place: number, name: string, seconds: number, ai: boolean): BoardEntry => ({
  place,
  name,
  ai,
  frames: Math.round(seconds * 60),
  seconds,
})

const challenge = (entries: BoardEntry[]): Challenge => {
  const board: Board = {
    game: 'blinkwisp',
    title: 'Blinkwisp',
    version: '3.0.2',
    released: '2026-11-14',
    frame_rate: 60,
    humans: entries.filter((shown) => !shown.ai).length,
    entries,
    ai_splits: [],
  }
  return { week: '2026-W49', starts: '2026-11-30T00:00:00Z', ends: '2026-12-07T00:00:00Z', board, previous: null }
}

describe('seasons', () => {
  it('names a season by its month', () => {
    expect(seasonLabel('2026-11')).toBe('November 2026')
  })

  it('names the fastest human of the week next to the AI record', () => {
    expect(challengeLeader(challenge([]))).toBe('No human time this week yet. The AI has not beaten it yet.')
    expect(challengeLeader(challenge([entry(1, 'Speedy', 61.5, false), entry(2, 'RetroSpeedLab AI', 62, true)]))).toBe(
      "Fastest human this week: Speedy in 1:01.50. The AI's record is 1:02.00.",
    )
  })

  it('tells whether last week’s winner beat the AI', () => {
    const winner = { week: '2026-W48', game: 'comet_courier', title: 'Pip Express', name: 'Speedy', seconds: 55 }
    expect(winnerLine({ ...winner, ai_seconds: 60 })).toBe(
      '2026-W48: Speedy won Pip Express in 0:55.00, faster than the AI.',
    )
    expect(winnerLine({ ...winner, ai_seconds: null })).toBe('2026-W48: Speedy won Pip Express in 0:55.00.')
  })

  it('credits the season champion with the boards they won', () => {
    expect(championLine({ name: 'Speedy', won: 2, boards: 24, theme: null })).toBe(
      '🏆 Season champion: Speedy, fastest human on 2 of 24 boards.',
    )
  })

  it("names the bonus level's theme once the champion picked it", () => {
    expect(championLine({ name: 'Speedy', won: 2, boards: 24, theme: 'Lava forge' })).toBe(
      "🏆 Season champion: Speedy, fastest human on 2 of 24 boards. They picked my next bonus level's theme: Lava forge.",
    )
  })
})
