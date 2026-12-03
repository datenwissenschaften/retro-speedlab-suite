import assert from 'node:assert/strict'
import { test } from 'vitest'
import { beatenLine } from './collection'
import type { GameEntry } from './intermission'

const game = (slug: string, run: GameEntry['run']): GameEntry => ({ slug, released: '2026-11-14', live: false, run })

test('the collection line counts the games with a full run', () => {
  const games = [
    game('comet_courier', { updated_at: '2026-11-24T07:59:59Z', won: true }),
    game('scarabogey', { updated_at: '2026-11-23T08:00:06Z', won: false }),
    game('hourgrit', null),
  ]
  assert.equal(beatenLine('RetroSpeedLab24', games), 'RetroSpeedLab24 · 1 of 3 beaten')
})

test('the collection line waits for the games to load', () => {
  assert.equal(beatenLine('RetroSpeedLab24', []), null)
})
