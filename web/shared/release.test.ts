import assert from 'node:assert/strict'
import { test } from 'vitest'
import { isNew } from './release'

test('a game is new for the fourteen days after its release', () => {
  assert.equal(isNew('2026-11-14', new Date('2026-11-27T23:59:00Z')), true)
  assert.equal(isNew('2026-11-14', new Date('2026-11-28T00:00:00Z')), false)
})
