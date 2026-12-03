import assert from 'node:assert/strict'
import { test } from 'vitest'
import { countdown, eventLine, roundProgress } from './liveSearch'

const search = { started_at: '2026-10-29T14:07:10Z', ends_at: '2026-10-29T14:09:10Z' }

test('the round counts down to its end and never below zero', () => {
  assert.equal(countdown(search, new Date('2026-10-29T14:07:38Z')), '1:32')
  assert.equal(countdown(search, new Date('2026-10-29T14:10:00Z')), '0:00')
  assert.equal(roundProgress(search, new Date('2026-10-29T14:08:10Z')), 0.5)
})

test('events read as short lines', () => {
  assert.equal(eventLine({ kind: 'found', state: 'Tower2', frames: 393 }), 'Reached Tower 2')
  assert.equal(eventLine({ kind: 'lab', state: 'Step2', frames: null }), 'Lab run for Step 2')
  assert.equal(
    eventLine({ kind: 'checkpoint', state: 'Bridge2', frames: 1476 }),
    'Checkpoint in Bridge 2, the search goes on from there',
  )
})
