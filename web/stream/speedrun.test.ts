import assert from 'node:assert/strict'
import { test } from 'vitest'
import { beatenText, goalOf, levelBest, nextState, objectives, savedLine, statusLine } from './speedrun'

const LEVELS = [
  { name: 'Level 1', states: ['Play', 'Gate'] },
  { name: 'Level 2', states: ['Level2', 'Tower2'] },
  { name: 'Level 3', states: ['Level3'] },
]
const LEVEL_1 = { level: 'Level 1', seconds: 41.5, level_seconds: 41.5, first_seconds: 48 }
const LEVEL_2 = { level: 'Level 2', seconds: 100, level_seconds: 58.5, first_seconds: null }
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

test('goals fall back to the state name and the next state runs across levels', () => {
  const current = run(120, false, [], { goals: { Tower2: 'Collect four keys' } })
  assert.equal(goalOf(current, 'Tower2'), 'Collect four keys')
  assert.equal(goalOf(current, 'Level3'), 'Clear Level 3')
  assert.equal(nextState(current, 'Gate'), 'Level2')
  assert.equal(nextState(current, 'Level3'), null)
  assert.equal(nextState({ ...current, opening: 'TitleScreen' }, 'TitleScreen'), 'Play')
})

test('objectives come from the run and fall back to the ending, the level and the goals', () => {
  const current = run(120, false, [], { goals: { Level2: 'Climb the first ledge' } })
  assert.deepEqual(
    objectives(current).map((row) => row.text),
    ['Reach the ending', 'Beat Level 2', 'Climb the first ledge', 'Clear Tower 2'],
  )
  const given = run(120, false, [], { objectives: [{ level: 'level', text: 'Beat Level 2 fast' }] })
  assert.equal(objectives(given)[1].text, 'Beat Level 2 fast')
  const won = run(120, true, [], { objectives: [{ level: 'game', text: 'Beat the game (Any%)' }], goals: {} })
  assert.deepEqual(
    objectives({ ...won, searching: 'Gate' }).map((row) => row.text),
    ['Find fewer frames', 'Shorten Level 1', 'Clear Gate', 'Clear Level 2'],
  )
})

test('the status line says in one sentence what the run is doing', () => {
  const now = new Date('2026-10-29T12:30:00+00:00')
  const stuck = { state: 'Tower2', since: '2026-10-29T10:15:00+00:00', searches: 3 }
  assert.equal(
    statusLine(run(100, false, [LEVEL_1]), false, now).text,
    'Searching Level 2: 1 of 3 levels cleared, the proven run is at 1:40.00.',
  )
  assert.deepEqual(statusLine(run(100, false, [LEVEL_1], { stuck }), false, now), {
    tone: 'stuck',
    text: 'Stuck in Tower 2 for 2 h 15 min after 3 tries. The lab team steps in if it stays stuck.',
  })
  assert.equal(statusLine(run(100, false, [LEVEL_1], { stuck }), true, now).tone, 'lab')
  assert.equal(statusLine(run(400, true, [LEVEL_1]), false, now).tone, 'won')
})

test('a beaten status line says when the search last cut the record and by how much', () => {
  const now = new Date('2026-10-29T12:30:00+00:00')
  const history = [
    { at: '2026-10-29T08:00:00Z', seconds: 90 },
    { at: '2026-10-29T09:00:00Z', seconds: 402.5 },
    { at: '2026-10-29T10:15:00Z', seconds: 400.2 },
  ]
  assert.equal(
    statusLine(run(400.2, true, [LEVEL_1], { history }), false, now).text,
    'Beaten from power-on in 6:40.20. The last record came 2 h 15 min ago, 2.30 s faster. Now the AI hunts for fewer frames.',
  )
  assert.equal(
    statusLine(run(402.5, true, [LEVEL_1], { history: history.slice(0, 2) }), false, now).text,
    'Beaten from power-on in 6:42.50. Now the AI hunts for fewer frames.',
  )
  assert.equal(
    statusLine(run(400, true, [LEVEL_1], { history: null }), false, now).text,
    'Beaten from power-on in 6:40.00. Now the AI hunts for fewer frames.',
  )
})

test('a beaten status line names the day of a record older than a day, not the hours since', () => {
  const now = new Date('2026-11-26T09:35:00Z')
  const history = [
    { at: '2026-11-24T08:43:16Z', seconds: 277.0833333333333 },
    { at: '2026-11-24T09:02:30Z', seconds: 274.71666666666664 },
  ]
  assert.equal(
    statusLine(run(274.71666666666664, true, [LEVEL_1], { history }), false, now).text,
    'Beaten from power-on in 4:34.71. The last record came on 24 Nov, 2.37 s faster. Now the AI hunts for fewer frames.',
  )
})

test('a stuck status line says how close the search came to the goal', () => {
  const now = new Date('2026-10-29T12:30:00+00:00')
  const stuck = { state: 'Tower2', since: '2026-10-29T10:15:00+00:00', searches: 3 }
  const closest = { Tower2: 601, Level3: 90 }
  assert.equal(
    statusLine(run(100, false, [LEVEL_1], { stuck, closest }), false, now).text,
    'Stuck in Tower 2 for 2 h 15 min after 3 tries, at best 601 frames before the goal. The lab team steps in if it stays stuck.',
  )
})

test('a status line stuck for over a day names the day it got stuck, not the hours', () => {
  const now = new Date('2026-11-25T06:02:00+00:00')
  const stuck = { state: 'GravelWalk', since: '2026-11-21T00:12:55+00:00', searches: 56 }
  assert.equal(
    statusLine(run(312.55, false, [LEVEL_1], { stuck }), false, now).text,
    'Stuck in Gravel Walk since 21 Nov after 56 tries. The lab team steps in if it stays stuck.',
  )
})

test('an own game run without category, timing, search, practice or records still fills every panel', () => {
  const now = new Date('2026-10-29T12:30:00+00:00')
  const bare = run(100, false, [LEVEL_1], {
    game: { id: 'pixel-pilgrim', title: 'Pixel Pilgrim', version: '1.0.0', collection: 'RetroSpeedLab24' },
  })
  assert.deepEqual(
    objectives(bare).map((row) => row.text),
    ['Reach the ending', 'Beat Level 2', 'Clear Level 2', 'Clear Tower 2'],
  )
  assert.equal(statusLine(bare, false, now).tone, 'search')
  assert.equal(
    statusLine(run(100, false, [], { stuck: { state: 'Tower2', since: now.toISOString(), searches: 1 } }), false, now)
      .text,
    'Stuck in Tower 2 for 0 min after 1 try. The lab team steps in if it stays stuck.',
  )
})

test('the best of a level is its split, else its beaten practice, else unknown', () => {
  const practice = {
    'Level 3': { reached: 'Level3', pieces: 1, frames: 600, seconds: 10, beaten: true, loaded: true, details: {} },
  }
  const played = run(120, true, [LEVEL_1, LEVEL_2], { practice })
  assert.equal(levelBest(played, 'Tower2'), 58.5)
  assert.equal(levelBest(played, 'Level3'), 10)
  assert.equal(levelBest(run(50, false, [LEVEL_1]), 'Level2'), null)
})

test('a level names the time the search cut from it', () => {
  assert.equal(savedLine(6.5), '−6.50 s cut')
})

test('a game is beaten the moment its run first reaches the ending, not when the next game on stream is already won', () => {
  const game = { id: 'goose_joust', title: 'Goose Joust', version: '1.0.0', collection: 'RetroSpeedLab24' }
  const other = { id: 'fusehop', title: 'Fusehop', version: '1.0.0', collection: 'RetroSpeedLab24' }
  const furthest = run(69.63, false, [LEVEL_1], { game })
  const full = run(160.82, true, [LEVEL_1, LEVEL_2], { game })
  assert.equal(beatenText(furthest, full), 'Goose Joust beaten from power-on in 2:40.82')
  assert.equal(beatenText(full, full), null)
  assert.equal(beatenText(null, full), null)
  assert.equal(beatenText(run(50, false, [LEVEL_1], { game: other }), full), null)
})
