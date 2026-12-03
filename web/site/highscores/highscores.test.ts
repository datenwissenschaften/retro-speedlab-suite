import { describe, expect, it } from 'vitest'
import { featuredBoards, humanPlays, rivalry, shownEntries } from './highscores'
import type { Board, BoardEntry } from '@shared/highscores'

const entry = (place: number, name: string, seconds: number): BoardEntry => ({
  place,
  name,
  ai: name === 'RetroSpeedLab AI',
  frames: Math.round(seconds * 60),
  seconds,
})

const board = (entries: BoardEntry[]): Board => ({
  game: 'comet_courier',
  title: 'Comet Courier',
  version: '1.1.0',
  released: '2026-11-14',
  frame_rate: 60,
  humans: entries.filter((shown) => !shown.ai).length,
  entries,
  ai_splits: [],
  plays: null,
  itch_plays: null,
})

const ai = (place: number) => entry(place, 'RetroSpeedLab AI', 144.61)

describe('highscores', () => {
  it('invites the first human while only the AI has won', () => {
    expect(rivalry(board([ai(1)]))).toBe('Only the AI has won. Be the first human.')
    expect(rivalry(board([]))).toBe('Nobody has won yet. Be the first.')
  })

  it('tells how far the AI leads or how many humans beat it', () => {
    expect(rivalry(board([ai(1), entry(2, 'Speedy', 150.0)]))).toBe('The AI leads the fastest human by 5.39 s.')
    expect(rivalry(board([entry(1, 'Speedy', 140.0), ai(2)]))).toBe('1 human ahead of the AI.')
  })

  it('counts human plays only once Umami has counted them', () => {
    expect(humanPlays(board([]))).toBe('Human plays are not counted yet.')
    const counts = { campaign: 3, endless: 2, won: 1 }
    const plays = { last_day: counts, last_week: counts, all_time: counts, counted_at: '2026-11-16T12:00:00Z' }
    expect(humanPlays({ ...board([]), plays })).toBe('Played 5 times by humans · 1 campaign win.')
    expect(humanPlays({ ...board([]), plays, itch_plays: plays })).toBe(
      'Played 5 times by humans · 1 campaign win. Plays on itch.io: 5.',
    )
  })

  it('reads a board that names no plays like one whose plays are not counted yet', () => {
    const older = board([])
    delete older.plays
    delete older.itch_plays
    expect(humanPlays(older)).toBe('Human plays are not counted yet.')
  })

  it('shows the podium and the AI wherever it is placed', () => {
    const humans = [1, 2, 3, 4].map((place) => entry(place, `Player ${place}`, 100 + place))
    expect(shownEntries(board([...humans, ai(5)])).map((shown) => shown.place)).toEqual([1, 2, 3, 5])
    expect(shownEntries(board([ai(1), entry(2, 'Speedy', 150.0)])).map((shown) => shown.name)).toEqual([
      'RetroSpeedLab AI',
      'Speedy',
    ])
  })

  it('features the top boards and adds the game on stream when it is not among them', () => {
    const boards = ['a', 'b', 'c', 'd'].map((game) => ({ ...board([]), game }))
    expect(featuredBoards(boards, 'd', 2).map((shown) => shown.game)).toEqual(['a', 'd'])
    expect(featuredBoards(boards, 'b', 2).map((shown) => shown.game)).toEqual(['a', 'b'])
    expect(featuredBoards(boards, null, 2).map((shown) => shown.game)).toEqual(['a', 'b'])
    expect(featuredBoards(boards, 'moon_miner', 6)).toEqual(boards)
  })
})
