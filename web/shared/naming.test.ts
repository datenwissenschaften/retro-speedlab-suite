import assert from 'node:assert/strict'
import { test } from 'vitest'
import { countLabel, counted, percentLabel, plural, words } from './naming'

test('savestate and phase names read as words', () => {
  assert.equal(words('Level1'), 'Level 1')
  assert.equal(words('Level1Boss'), 'Level 1 Boss')
  assert.equal(words('FindTheKey'), 'Find The Key')
  assert.equal(words('Play'), 'Play')
})

test('a count of one names one thing and every other count names many', () => {
  assert.equal(counted(1, 'viewer'), '1 viewer')
  assert.equal(counted(0, 'viewer'), '0 viewers')
  assert.equal(counted(2, 'frame'), '2 frames')
  assert.equal(plural(1, 'bit'), 'bit')
})

test('counts read with thousands separators and shares as whole percents', () => {
  assert.equal(countLabel(12345), '12,345')
  assert.equal(percentLabel(0.256), '26%')
})
