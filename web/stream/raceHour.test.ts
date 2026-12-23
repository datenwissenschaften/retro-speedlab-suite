import assert from 'node:assert/strict'
import { test } from 'vitest'
import type { BoardEntry, Winner } from '@shared/highscores'
import { type RaceHour, raceLine, raceTitle, racingGame } from './raceHour'

const AI: BoardEntry = { place: 2, name: 'RetroSpeedLab AI', ai: true, frames: 3600, seconds: 60 }
const SPEEDY: BoardEntry = { place: 1, name: 'Speedy', ai: false, frames: 3480, seconds: 58 }
const WINNER: Winner = {
  week: '2026-12-24',
  game: 'comet_courier',
  title: 'Comet Courier',
  name: 'Ada',
  seconds: 55,
  ai_seconds: 60,
}

const race = (live: boolean, humans: number, previous: Winner | null): RaceHour => ({
  day: '2026-12-25',
  starts: '2026-12-25T19:00:00Z',
  ends: '2026-12-25T20:00:00Z',
  live,
  board: {
    game: 'blinkwisp',
    title: 'Blinkwisp',
    version: '1.0.0',
    released: '2026-11-14',
    frame_rate: 60,
    humans,
    entries: humans === 0 ? [AI] : [SPEEDY, AI],
    ai_splits: [],
  },
  previous,
})

test('during the hour the race panel counts the racers and says where to race the AI', () => {
  assert.equal(raceTitle(race(true, 1, null)), 'Race hour · live now · Blinkwisp')
  assert.equal(raceLine(race(true, 1, null)), '1 racer · race the AI at games.retrospeedlab.com')
  assert.equal(raceLine(race(true, 0, null)), 'Be the first racer · race the AI at games.retrospeedlab.com')
})

test('outside the hour the race panel names the next race and the last winner', () => {
  assert.equal(raceTitle(race(false, 0, null)), 'Race hour · Blinkwisp')
  assert.equal(raceLine(race(false, 0, null)), 'Next race at 19:00 UTC')
  assert.equal(raceLine(race(false, 0, WINNER)), 'Next race at 19:00 UTC · last won by Ada in 0:55.00')
})

test('only a live race takes over the stream’s replay', () => {
  assert.equal(racingGame(race(true, 0, null)), 'blinkwisp')
  assert.equal(racingGame(race(false, 0, null)), null)
  assert.equal(racingGame(null), null)
})
