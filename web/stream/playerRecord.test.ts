import { describe, expect, test } from 'vitest'
import type { Board, BoardEntry } from '@shared/highscores'
import { newPlayerRecords } from './playerRecord'

const entry = (name: string, ai: boolean, frames: number): BoardEntry => ({
  place: 1,
  name,
  ai,
  frames,
  seconds: frames / 30,
})

const board = (entries: BoardEntry[]): Board => ({
  game: 'pip_express',
  title: 'Pip Express',
  version: '1.0.0',
  released: '2026-12-01',
  frame_rate: 30,
  humans: entries.filter((shown) => !shown.ai).length,
  entries,
  ai_splits: [],
})

describe('Feature: a new human record plays the jingle on stream', () => {
  test('Scenario: the records there when the stream starts stay quiet', () => {
    expect(newPlayerRecords([board([entry('Ada', false, 9000)])], new Map(), false)).toEqual([])
  })

  test('Scenario: a faster human time is a new record', () => {
    const seen = new Map<string, number>()
    newPlayerRecords([board([entry('Ada', false, 9000)])], seen, false)
    const records = newPlayerRecords([board([entry('Bo', false, 8100), entry('AI', true, 8400)])], seen, true)
    expect(records.map((record) => record.text)).toEqual(['Bo set the human record in Pip Express: 4:30.00'])
  })

  test('Scenario: the first human time on a game is a new record', () => {
    const seen = new Map<string, number>()
    newPlayerRecords([board([entry('AI', true, 8400)])], seen, false)
    expect(newPlayerRecords([board([entry('AI', true, 8400), entry('Ada', false, 9000)])], seen, true)).toHaveLength(1)
  })

  test('Scenario: the same record or a slower time stays quiet', () => {
    const seen = new Map<string, number>()
    newPlayerRecords([board([entry('Ada', false, 9000)])], seen, false)
    expect(newPlayerRecords([board([entry('Ada', false, 9000)])], seen, true)).toEqual([])
  })
})
