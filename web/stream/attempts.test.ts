import assert from 'node:assert/strict'
import { test } from 'vitest'
import { type Search } from '@shared/types'
import { wantsAttempts } from './attempts'

const search: Search = {
  state: 'searching',
  round: 1,
  rounds: 3,
  beat: null,
  started_at: '2026-12-25T10:00:00Z',
  ends_at: '2026-12-25T12:00:00Z',
  workers: [],
  cells: 0,
  frames: 0,
  frames_per_second: 0,
  best_frames: null,
}

test('the search cam asks for the attempts mosaic only while the search still reports', () => {
  assert.equal(wantsAttempts(search, false), true)
  assert.equal(wantsAttempts(search, true), false)
  assert.equal(wantsAttempts(null, false), false)
})
