import { describe, expect, it } from 'vitest'
import { gamePulse, homepageNumbers, labStep } from './live'
import type { SourceNumber } from '@shared/lake'
import type { LivePulse } from './types'

const AT = '2026-11-15T20:00:00Z'

const pulse: LivePulse = {
  search: [
    {
      game: 'comet_courier',
      attempts_last_hour: 30,
      attempts_per_minute: 0.6,
      crossings_last_hour: 4,
      frames_saved_last_hour: 120,
      improvements_last_hour: 3,
      records_last_hour: 1,
      last_event_at: AT,
      updated_at: AT,
    },
  ],
  policy: [],
  lab: {
    game: 'blinkwisp',
    stamp: '2026-11-15T1935',
    kind: 'finished',
    outcome: 'deployed',
    commits: 2,
    last_event_at: AT,
  },
  chat: null,
}

const number = (source: string, name: string): SourceNumber => ({
  source,
  metric: name,
  label: name,
  value: 3,
  unit: '',
  window: 'all time',
  computed_at: AT,
})

describe('live', () => {
  it('keeps only the pulse of the game asked for', () => {
    expect(gamePulse(pulse, 'comet_courier').search?.frames_saved_last_hour).toBe(120)
    expect(gamePulse(pulse, 'comet_courier').lab).toBeNull()
    expect(gamePulse(null, 'comet_courier')).toEqual({ search: null, policy: null, lab: null })
  })

  it('names the lab step with its outcome', () => {
    expect(labStep(pulse.lab!)).toBe('The lab run finished: deployed')
  })

  it('picks the homepage numbers in their order', () => {
    const picked = homepageNumbers([
      number('github', 'commits_7d'),
      number('twitch', 'followers'),
      number('umami', 'visits'),
    ])
    expect(picked.map((item) => item.source)).toEqual(['twitch', 'github'])
  })
})
