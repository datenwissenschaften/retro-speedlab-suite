import assert from 'node:assert/strict'
import { test } from 'vitest'
import { minutesLeft, stopwatch } from './runtime'

const at = (iso) => new Date(iso)

test('the stopwatch reads minutes, seconds and hundredths of the run', () => {
  assert.equal(stopwatch(null), '—')
  assert.equal(stopwatch(0), '0:00.00')
  assert.equal(stopwatch(7.256), '0:07.25')
  assert.equal(stopwatch(83.5), '1:23.50')
  assert.equal(stopwatch(0.29), '0:00.29')
})

test('a lab run counts down whole minutes and never shows zero', () => {
  assert.equal(minutesLeft('2026-10-01T09:00:00Z', at('2026-10-01T08:15:30Z')), 45)
  assert.equal(minutesLeft('2026-10-01T09:00:00Z', at('2026-10-01T08:59:50Z')), 1)
  assert.equal(minutesLeft('2026-10-01T09:00:00Z', at('2026-10-01T09:05:00Z')), 1)
})
