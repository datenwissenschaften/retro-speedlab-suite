import assert from 'node:assert/strict'
import { test } from 'vitest'
import { memoryAt } from './movieMemory'

const MEMORY = {
  version: 'abc',
  every: 6,
  keys: ['lives', 'score', 'x', 'y'],
  samples: [
    [3, 0, null, null],
    [3, 100, 40, 12],
    [2, 100, 44, 12],
  ],
}

test('the memory at the playhead is the sample of its frame, without values the game does not have there', () => {
  assert.deepEqual(memoryAt(MEMORY, 60, 0), { lives: 3, score: 0 })
  assert.deepEqual(memoryAt(MEMORY, 60, 0.1), { lives: 3, score: 100, x: 40, y: 12 })
  assert.deepEqual(memoryAt(MEMORY, 60, 99), { lives: 2, score: 100, x: 44, y: 12 })
})
