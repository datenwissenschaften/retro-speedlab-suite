import assert from 'node:assert/strict'
import { describe, test } from 'vitest'
import type { GameEntry } from './intermission'
import { queuedResult, upNext } from './replayQueue'

const run = (won: boolean, seconds: number, cleared: number): GameEntry['run'] => ({
  updated_at: '2026-12-13T02:00:14Z',
  won,
  seconds,
  levels_cleared: cleared,
  levels: 6,
})
const game = (slug: string, played: GameEntry['run']): GameEntry => ({
  slug,
  title: slug.toUpperCase(),
  pitch: `${slug} pitch`,
  released: '2026-11-14',
  live: false,
  run: played,
})

describe('Feature: the intermission shows which replays come next', () => {
  const games = ['a', 'b', 'c', 'd', 'e'].map((slug) => game(slug, run(true, 300, 6)))

  test('Scenario: the next three games of the reel follow the replayed one and wrap around', () => {
    const next = upNext(['a', 'b', 'c', 'd', 'e'], 'd', games)
    assert.deepEqual(
      next.map((entry) => entry.slug),
      ['e', 'a', 'b'],
    )
  })

  test('Scenario: a game without a stored run or missing from the collection is left out', () => {
    const shown = [game('a', run(true, 300, 6)), game('b', null), game('c', run(true, 280, 6))]
    assert.deepEqual(
      upNext(['a', 'b', 'x', 'c'], 'a', shown).map((entry) => entry.slug),
      ['c'],
    )
  })

  test('Scenario: a reel of one game has nothing next', () => {
    assert.deepEqual(upNext(['a'], 'a', games), [])
  })

  test('Scenario: a beaten game shows the AI time, an unbeaten one how far the AI got', () => {
    assert.equal(queuedResult(run(true, 293.66, 6)), '4:53.66')
    assert.equal(queuedResult(run(false, 120, 3)), '3 of 6 levels')
  })
})
