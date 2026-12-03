import assert from 'node:assert/strict'
import { test } from 'vitest'
import {
  FULL_RUN,
  SEARCH_CAM_MS,
  direct,
  firstDirection,
  sceneLabel,
  searchCamDuration,
  type Cue,
  type Direction,
} from './director'
import { fixedRanking, type Ranking } from '@shared/ranking'

const QUIET: Cue = {
  now: 0,
  movie: true,
  attempts: true,
  lab: false,
  compare: null,
  ended: false,
  intermission: false,
  searchCamMs: SEARCH_CAM_MS,
}
const at = (direction: Direction, cue: Partial<Cue>) => direct(direction, { ...QUIET, ...cue })
const scene = (name: Direction['scene'], since: number): Direction => ({
  scene: name,
  since,
  compare: null,
})

test('the stream opens on the search cam until a movie is loaded, then cuts to the run at once', () => {
  const waiting = at(firstDirection(0), { movie: false, now: 5000 })
  assert.equal(waiting.scene, 'search')
  assert.equal(at(waiting, { now: 6000 }).scene, 'run')
})

test('the run plays to its end, then the search cam shows for a minute, then the run again', () => {
  const run = scene('run', 0)
  assert.equal(at(run, { now: 300000 }), run)
  const search = at(run, { now: 40000, ended: true })
  assert.deepEqual(search, scene('search', 40000))
  assert.equal(at(search, { now: 40000 + SEARCH_CAM_MS - 1 }), search)
  assert.deepEqual(at(search, { now: 40000 + SEARCH_CAM_MS }), scene('run', 40000 + SEARCH_CAM_MS))
})

test('a faster segment cuts in with its comparison once, even in the middle of the run', () => {
  const compare = at(scene('run', 0), { now: 10000, compare: 'v1' })
  assert.deepEqual(compare, { scene: 'compare', since: 10000, compare: 'v1' })
  assert.equal(at(compare, { now: 20000, compare: 'v1' }), compare)
  assert.equal(at(compare, { now: 30000, compare: 'v1', ended: true }).scene, 'run')
})

test('a lab run holds the screen until it ends, then the rotation goes on', () => {
  const lab = at(scene('run', 0), { now: 1000, lab: true })
  assert.deepEqual(lab, scene('lab', 1000))
  assert.equal(at(lab, { now: 9000, lab: true }), lab)
  assert.equal(at(lab, { now: 10000 }).scene, 'run')
})

test('without a movie the search cam stays and hands over to the run the moment one loads', () => {
  const search = at(scene('lab', 0), { now: 1000, movie: false })
  assert.equal(search.scene, 'search')
  assert.equal(at(search, { now: 2000, movie: false }), search)
  assert.equal(at(search, { now: 3000 }).scene, 'run')
})

test('without a search cam picture the run keeps playing instead of an empty search cam', () => {
  const run = scene('run', 0)
  assert.equal(at(run, { now: 40000, ended: true, attempts: false }), run)
  assert.deepEqual(at(scene('search', 0), { now: 1000, attempts: false }), scene('run', 1000))
})

test('until a full run exists the run scene names the level whose best attempt plays', () => {
  assert.equal(sceneLabel('run', 'Level 2'), 'Best · Level 2')
  assert.equal(sceneLabel('run', 'CourierMenu'), 'Best · Courier Menu')
  assert.equal(sceneLabel('run', FULL_RUN), 'The run')
  assert.equal(sceneLabel('search', 'Level 2'), 'Search cam')
})

test('a silent search takes the screen over even from a comparison and hands it back to the run', () => {
  const intermission = at(scene('compare', 0), { now: 1000, intermission: true, compare: 'v1' })
  assert.deepEqual(intermission, scene('intermission', 1000))
  assert.equal(at(intermission, { now: 2000, intermission: true }), intermission)
  assert.equal(at(intermission, { now: 3000 }).scene, 'run')
  assert.equal(at(intermission, { now: 3000, movie: false }).scene, 'search')
})

const learned = (searchShare: number): Ranking => ({
  mode: 'adaptive',
  reason: 'learned order',
  items: [
    { item: 'search', share: searchShare },
    { item: 'run', share: 1 - searchShare },
  ],
})

test('a fixed, missing or unranked search cam keeps exactly its minute', () => {
  assert.equal(searchCamDuration(fixedRanking('switched off')), SEARCH_CAM_MS)
  assert.equal(searchCamDuration(fixedRanking('ranking unavailable')), SEARCH_CAM_MS)
  assert.equal(
    searchCamDuration({ mode: 'adaptive', reason: 'learned order', items: [{ item: 'run', share: 1 }] }),
    SEARCH_CAM_MS,
  )
})

test('a learned ranking stretches or shortens the search cam by its share, at most by half', () => {
  assert.equal(searchCamDuration(learned(0.6)), SEARCH_CAM_MS * 1.2)
  assert.equal(searchCamDuration(learned(0.9)), SEARCH_CAM_MS * 1.5)
  assert.equal(searchCamDuration(learned(0.1)), SEARCH_CAM_MS * 0.5)
  assert.equal(searchCamDuration({ ...learned(0.5), mode: 'holdout' }), SEARCH_CAM_MS)
})

test('the search cam holds for the learned duration before the run comes back', () => {
  const search = scene('search', 0)
  const longer = SEARCH_CAM_MS * 1.5
  assert.equal(at(search, { now: longer - 1, searchCamMs: longer }), search)
  assert.equal(at(search, { now: longer, searchCamMs: longer }).scene, 'run')
})
