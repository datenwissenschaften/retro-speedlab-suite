import { describe, expect, it } from 'vitest'
import { arcadeRows, featuredBoards, rivalry, shownEntries } from './highscores'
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

describe('Feature: an arcade high-score table that never invents players', () => {
  it.each([
    { humans: 0, shown: 0, open: 4 },
    { humans: 1, shown: 1, open: 3 },
    { humans: 3, shown: 3, open: 2 },
    { humans: 6, shown: 3, open: 2 },
  ])(
    'Given $humans humans, when the table renders, then $shown real rows and $open open slots show',
    ({ humans, shown, open }) => {
      const people = Array.from({ length: humans }, (_, index) => entry(index + 2, `Player ${index + 1}`, 150 + index))
      const rows = arcadeRows(board([ai(1), ...people]))
      expect(rows.humans).toHaveLength(shown)
      expect(rows.open).toBe(open)
      expect(rows.record).toEqual(ai(1))
    },
  )
})

describe('highscores', () => {
  it('invites the first human while only the AI has won', () => {
    expect(rivalry(board([ai(1)]))).toBe('Only the AI has won. Be the first human.')
    expect(rivalry(board([]))).toBe('Nobody has won yet. Be the first.')
  })

  it('tells how far the AI leads or how many humans beat it', () => {
    expect(rivalry(board([ai(1), entry(2, 'Speedy', 150.0)]))).toBe('The AI leads the fastest human by 5.39 s.')
    expect(rivalry(board([entry(1, 'Speedy', 140.0), ai(2)]))).toBe('1 human ahead of the AI.')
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
