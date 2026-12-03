import { describe, expect, it } from 'vitest'
import { numberLabel, sourceName } from './lake'

const NUMBER = { source: 'github', metric: 'commits', label: 'Commits', window: '7 days', computed_at: '' }

describe('lake source numbers', () => {
  it('label a whole number with its unit and a fraction to one decimal', () => {
    expect(numberLabel({ ...NUMBER, value: 1234, unit: 'commits' })).toBe('1,234 commits')
    expect(numberLabel({ ...NUMBER, value: 2.25, unit: '' })).toBe('2.3')
  })

  it('name a known source and keep an unknown one as it came', () => {
    expect(sourceName('itch')).toBe('itch.io')
    expect(sourceName('other')).toBe('other')
  })
})
