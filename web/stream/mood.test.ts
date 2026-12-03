import { describe, expect, it } from 'vitest'
import { moodOf, RECORD_MOOD_MS } from './mood'

describe('mood', () => {
  it('celebrates a fresh feat before it frets about being stuck', () => {
    const now = Date.parse('2026-11-04T12:00:00Z')
    expect(moodOf(true, '2026-11-04T11:59:00Z', now)).toBe('record')
    expect(moodOf(true, new Date(now - RECORD_MOOD_MS - 1).toISOString(), now)).toBe('stuck')
    expect(moodOf(false, null, now)).toBe('focused')
  })
})
