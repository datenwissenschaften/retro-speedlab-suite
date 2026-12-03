import assert from 'node:assert/strict'
import { test } from 'vitest'
import { mergedLog } from './streamLog'

test('the log merges engine events and questions, newest first', () => {
  const events = [{ at: '2026-10-29T10:00:00Z', kind: 'found', state: 'Tower2', frames: 1 }]
  assert.deepEqual(
    mergedLog(events, [{ at: '2026-10-29T11:00:00Z', viewer: 'nesfan', question: 'Why?', answer: 'Because.' }]).map(
      (entry) => entry.text,
    ),
    ['nesfan asked: Why?', 'Reached Tower 2'],
  )
})
