import assert from 'node:assert/strict'
import { test } from 'vitest'
import {
  bestSeed,
  emblemOf,
  mosaicColumns,
  mosaicRows,
  roleName,
  roleOf,
  shortId,
  tileLine,
  tileName,
  workerNames,
} from './mosaic'

const worker = (seed: number, cells: number, best: number | null) => ({ seed, cells, frames: 0, best_frames: best })

test('nine workers fill three rows of three, three fill two rows and two share one row', () => {
  assert.deepEqual([mosaicColumns(9), mosaicRows(9)], [3, 3])
  assert.deepEqual([mosaicColumns(3), mosaicRows(3)], [2, 2])
  assert.deepEqual([mosaicColumns(2), mosaicRows(2)], [2, 1])
})

test('a tile names its worker by a short seed id, its cells and its best exit', () => {
  assert.equal(shortId(1834567), `#${(1834567).toString(36).slice(-4).toUpperCase()}`)
  assert.equal(shortId(1834567).length, 5)
  assert.equal(tileLine(worker(1, 4770, 393)), '4.8K cells · 393 f')
  assert.equal(tileLine(worker(1, 12, null)), '12 cells')
  assert.equal(tileLine(undefined), '')
})

test('the best worker has the fewest frames to the exit', () => {
  assert.equal(bestSeed([worker(1, 0, null), worker(2, 0, 400), worker(3, 0, 393), worker(4, 0, 395)]), 3)
  assert.equal(bestSeed([worker(1, 0, null)]), null)
})

test('a tile names the search mode or the policy', () => {
  const searching = { seed: 7, mode: 'frontier', cells: 4770, frames: 900, best_frames: 393 }
  const playing = { seed: 8, mode: 'policy', cells: 24, frames: 3072, best_frames: null }
  assert.equal(tileLine(searching), 'frontier · 4.8K cells · 393 f')
  assert.equal(tileLine(playing), '24 episodes')
  assert.equal(tileName(8, playing, new Map()), 'PPO')
  assert.equal(tileName(7, searching, new Map()), shortId(7))
  assert.equal(tileName(7, searching, new Map([[7, 'Ada']])), 'Ada')
})

test('a tile shows the emblem of its role, and a policy worker without a role is the PPO trainer', () => {
  const beam = { seed: 9, role: 'beam-scout', mode: 'beam', cells: 0, frames: 0, best_frames: null }
  const playing = { seed: 8, mode: 'policy', cells: 24, frames: 3072, best_frames: null }
  assert.equal(roleOf(beam), 'beam-scout')
  assert.equal(roleOf(playing), 'ppo')
  assert.equal(roleOf(worker(1, 0, null)), null)
  assert.equal(emblemOf('beam-scout'), '/images/roles/role-beam-scout.webp')
  assert.equal(roleName('vision-scout'), 'Vision Scout')
})

test("viewers' names go to the search workers in order, never to the policy", () => {
  const workers = [
    { seed: 1, mode: 'policy', cells: 0, frames: 0, best_frames: null },
    worker(2, 0, null),
    worker(3, 0, null),
  ]
  assert.deepEqual([...workerNames(workers, ['Ada'])], [[2, 'Ada']])
  assert.deepEqual(
    [...workerNames(workers, ['Ada', 'Bob', 'Cyd'])],
    [
      [2, 'Ada'],
      [3, 'Bob'],
    ],
  )
})
