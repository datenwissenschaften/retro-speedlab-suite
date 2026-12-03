import assert from 'node:assert/strict'
import { test } from 'vitest'
import { supportNoteShown, unseenThanks } from './support'

const MINUTE = 60_000

test('the support note shows for 20 seconds every ten minutes and right after a moment', () => {
  assert.equal(supportNoteShown(30 * MINUTE + 5_000, null), true)
  assert.equal(supportNoteShown(30 * MINUTE + 25_000, null), false)
  assert.equal(supportNoteShown(34 * MINUTE + 10_000, 34 * MINUTE), true)
  assert.equal(supportNoteShown(34 * MINUTE + 30_000, 34 * MINUTE), false)
})

test('only thanks not shown before are new, oldest first', () => {
  const said = (id: string) => ({ id, at: '2026-11-25T10:00:00Z', text: `${id} bought the lab a coffee` })
  assert.deepEqual(
    unseenThanks([said('c'), said('b'), said('a')], new Set(['a'])).map((thanks) => thanks.id),
    ['b', 'c'],
  )
})
