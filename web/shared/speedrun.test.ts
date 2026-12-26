import assert from 'node:assert/strict'
import { test } from 'vitest'
import { levelRows, levelsBeaten } from './speedrun'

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

test('every level of a full run has a row with its time, split and the current level', () => {
  const events = [{ at: '2026-10-29T12:00:00Z', kind: 'improved', state: 'Gate', frames: 300 }]
  assert.deepEqual(levelRows(run(120, true, [LEVEL_1, LEVEL_2], { events }), 'Tower2'), [
    {
      level: 'Level 1',
      time: 41.5,
      saved: 6.5,
      practice: null,
      progress: null,
      beaten: false,
      split: 41.5,
      current: false,
    },
    {
      level: 'Level 2',
      time: 58.5,
      saved: null,
      practice: null,
      progress: null,
      beaten: false,
      split: 100,
      current: true,
    },
    {
      level: 'Level 3',
      time: null,
      saved: null,
      practice: null,
      progress: null,
      beaten: false,
      split: null,
      current: false,
    },
  ])
})

test('the part before the first level leads the splits like a level and is not counted as one', () => {
  const opening = { level: 'TitleScreen', seconds: 2.5, level_seconds: 2.5, first_seconds: 3 }
  const current = run(120, true, [opening, LEVEL_1], { opening: 'TitleScreen' })
  assert.deepEqual(levelRows(current, 'TitleScreen').slice(0, 2), [
    {
      level: 'Title Screen',
      time: 2.5,
      saved: 0.5,
      practice: null,
      progress: null,
      beaten: false,
      split: 2.5,
      current: true,
    },
    {
      level: 'Level 1',
      time: 41.5,
      saved: 6.5,
      practice: null,
      progress: null,
      beaten: false,
      split: 41.5,
      current: false,
    },
  ])
  assert.equal(levelRows(current, 'Play')[0].current, false)
  assert.equal(
    levelRows(current, null).some((row) => row.current),
    false,
  )
  assert.equal(levelsBeaten({ ...current, won: false }), '1 of 3')
  assert.equal(levelsBeaten(current), '3 of 3')
})

test('every level shows how far it got, a practised level its italic time once beaten', () => {
  const practice = {
    'Level 1': {
      reached: 'Gate',
      pieces: 2,
      frames: 2400,
      seconds: 40,
      beaten: false,
      loaded: false,
      details: { weight: 12 },
    },
    'Level 2': { reached: 'Level2', pieces: 3, frames: 900, seconds: 15, beaten: false, loaded: true, details: {} },
    'Level 3': { reached: 'Level4', pieces: 1, frames: 4530, seconds: 75.5, beaten: true, loaded: true, details: {} },
  }
  const rows = levelRows(run(41.5, false, [LEVEL_1], { practice }), 'Level3')
  assert.deepEqual(
    rows.map(({ time, split }) => ({ time, split })),
    [
      { time: 41.5, split: null },
      { time: null, split: null },
      { time: null, split: null },
    ],
  )
  assert.deepEqual(
    rows.map(({ level, practice, progress, beaten, current }) => ({ level, practice, progress, beaten, current })),
    [
      { level: 'Level 1', practice: null, progress: 'Gate · 2 pieces · weight 12', beaten: false, current: false },
      { level: 'Level 2', practice: null, progress: 'practising · 3 pieces', beaten: false, current: false },
      { level: 'Level 3', practice: 75.5, progress: 'beaten', beaten: true, current: true },
    ],
  )
  const closest = { Tower2: 145, Level2: 390, Level3: 5 }
  const near = levelRows(run(41.5, false, [LEVEL_1], { practice, closest }), 'Level3')
  assert.deepEqual(
    near.map(({ progress }) => progress),
    ['Gate · 2 pieces · weight 12', 'practising · 3 pieces · 145 frames before the goal', 'beaten'],
  )
})

test('a level names the time the search saved since its first clear, in whole frames and only when it got faster', () => {
  const same = { level: 'Level 2', seconds: 100, level_seconds: 58.5, first_seconds: 58.500000001 }
  assert.deepEqual(
    levelRows(run(100, true, [LEVEL_1, same]), 'Level2').map(({ saved }) => saved),
    [6.5, null, null],
  )
  const cut = { level: 'Level 3', seconds: 160, level_seconds: 60, first_seconds: 60.004 }
  assert.deepEqual(
    levelRows(run(160, true, [LEVEL_1, LEVEL_2, cut]), 'Level3').map(({ saved }) => saved),
    [6.5, null, null],
  )
})

test('an own game run without category, timing, search, practice or records still fills the splits', () => {
  const bare = run(100, false, [LEVEL_1], {
    game: { id: 'pixel-pilgrim', title: 'Pixel Pilgrim', version: '1.0.0', collection: 'RetroSpeedLab24' },
  })
  assert.equal(levelsBeaten(bare), '1 of 3')
  assert.equal(levelRows(bare, 'Level2').length, 3)
})
