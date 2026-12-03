import assert from 'node:assert/strict'
import { test } from 'vitest'
import {
  bestAttemptVideo,
  fullRunVideo,
  gameLine,
  progressLine,
  savedLine,
  searchLine,
  splitRows,
  stuckLine,
} from './speedrun'

const LEVELS = [
  { name: 'Level 1', states: ['Play', 'Gate'] },
  { name: 'Level 2', states: ['Level2', 'Tower2'] },
  { name: 'Level 3', states: ['Level3'] },
]
const LEVEL_1 = { level: 'Level 1', seconds: 41.5, level_seconds: 41.5, first_seconds: 48 }
const run = (seconds, won, splits, extra = {}) => ({
  frames: Math.round(seconds * 60),
  seconds,
  frame_rate: 60,
  segments: [],
  splits,
  levels: LEVELS,
  reached: 'Level2',
  won,
  searching: 'Level2',
  stuck: null,
  updated_at: '2026-10-29T12:00:00+00:00',
  ...extra,
})

test('before the run beats the game it counts the levels cleared', () => {
  assert.equal(progressLine(run(120, false, [LEVEL_1])), '1 of 3 levels cleared')
  assert.equal(progressLine(run(400, true, [LEVEL_1])), 'Beaten from power-on in 6:40.00')
})

test('the game line names the game, its collection and its category', () => {
  const game = { id: 'comet_courier', title: 'Comet Courier', collection: 'RetroSpeedLab24', category: 'Any%' }
  assert.equal(gameLine(game), 'Comet Courier · RetroSpeedLab24 · Any%')
  assert.equal(gameLine({ ...game, category: null }), 'Comet Courier · RetroSpeedLab24')
})

test('the search line names the state and the goal the AI works toward there', () => {
  const goals = { Level2: 'Climb the tower and ring the bell' }
  assert.equal(searchLine(run(120, false, [LEVEL_1], { goals })), 'Level 2: Climb the tower and ring the bell')
  assert.equal(searchLine(run(120, false, [LEVEL_1], { goals: {} })), 'Level 2')
  assert.equal(searchLine(run(400, true, [LEVEL_1], { goals })), 'Shaving frames')
})

test('a stuck search names the state, how often it tried and since when', () => {
  assert.equal(
    stuckLine({ state: 'Step2', since: '2026-10-29T10:01:30+00:00', searches: 3 }, 'Oct 29, 12:01 GMT+2'),
    'Stuck in Step 2 · 3 tries · since Oct 29, 12:01 GMT+2',
  )
})

test('a level names the time the search saved since its first clear', () => {
  assert.equal(savedLine(11.266666), '−11.27 s since its first clear')
})

test('the full run video plays once the game is beaten from power-on, the best attempt until then', () => {
  const held = (won, run_video, movie_video) => run(120, won, [], { run_video, movie_video })
  assert.equal(fullRunVideo(held(true, 'abc123', 'def456')), 'abc123')
  assert.equal(fullRunVideo(held(false, 'abc123', 'def456')), null)
  assert.equal(bestAttemptVideo(held(true, 'abc123', 'def456')), null)
  assert.equal(bestAttemptVideo(held(false, 'abc123', 'def456')), 'def456')
  assert.equal(bestAttemptVideo(held(true, null, 'def456')), 'def456')
  assert.equal(bestAttemptVideo(held(false, null, null)), null)
})

test('only a game the AI is searching right now marks the level it searches', () => {
  const searched = run(120, false, [LEVEL_1], { search: { state: 'Tower2' } })
  assert.deepEqual(
    splitRows(searched, true).map((row) => row.current),
    [false, true, false],
  )
  assert.deepEqual(
    splitRows(searched, false).map((row) => row.current),
    [false, false, false],
  )
})
