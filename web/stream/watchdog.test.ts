import assert from 'node:assert/strict'
import { test } from 'vitest'
import { RECOVER_AFTER_MS, RELOAD_AFTER_MS, RELOAD_GAP_MS, remedy } from './watchdog'

test('a fresh picture needs no remedy', () => {
  assert.equal(remedy(RECOVER_AFTER_MS - 1, null, null), 'none')
})

test('a stale picture is recovered first, at most once per recovery interval', () => {
  assert.equal(remedy(RECOVER_AFTER_MS, null, null), 'recover')
  assert.equal(remedy(RECOVER_AFTER_MS + 5_000, 5_000, null), 'none')
  assert.equal(remedy(RELOAD_AFTER_MS - 1, RECOVER_AFTER_MS, null), 'recover')
})

test('a picture stale past the reload threshold reloads the page', () => {
  assert.equal(remedy(RELOAD_AFTER_MS, 5_000, null), 'reload')
  assert.equal(remedy(RELOAD_AFTER_MS, 5_000, RELOAD_GAP_MS), 'reload')
})

test('a reload within the reload gap holds the last frame and keeps recovering', () => {
  assert.equal(remedy(RELOAD_AFTER_MS * 10, 5_000, RELOAD_GAP_MS - 1), 'none')
  assert.equal(remedy(RELOAD_AFTER_MS * 10, RECOVER_AFTER_MS, RELOAD_GAP_MS - 1), 'recover')
})
