import assert from 'node:assert/strict'
import { test } from 'vitest'
import { beatenLine } from './collection'
import type { GameEntry } from './intermission'

const game = (slug: string, won: boolean | null): GameEntry => ({
  slug,
  title: slug,
  version: '2.0.0',
  pitch: '',
  released: '2026-11-14',
  live: false,
  run: won === null ? null : { updated_at: '2026-11-24T07:59:59Z', won, seconds: 300, levels_cleared: 6, levels: 6 },
})

test('the collection line counts the games with a full run', () => {
  const games = [game('comet_courier', true), game('scarabogey', false), game('hourgrit', null)]
  assert.equal(beatenLine('RetroSpeedLab24', games), 'RetroSpeedLab24 · 1 of 3 beaten')
})

test('the collection line waits for the games to load', () => {
  assert.equal(beatenLine('RetroSpeedLab24', []), null)
})
