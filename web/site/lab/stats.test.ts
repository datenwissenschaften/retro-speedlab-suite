import { describe, expect, it } from 'vitest'
import { dayKeyIn, reportTitle, stampDate, timeIn } from '@shared/time'
import { progressLine, progressShare, reportOf } from './stats'
import type { LabRunSummary, Outcome } from '@shared/types'

const run = (stamp: string, outcome: Outcome, minutes: number, cost: number): LabRunSummary => ({
  game: 'game',
  stamp,
  outcome,
  cost_usd: cost,
  minutes,
  turns: 10,
  subagents: 2,
  commits: 3,
  tool_errors: 1,
  progress: null,
})

const RUNS = [
  run('2026-11-04T1000', 'deployed', 30, 2),
  run('2026-11-03T2350', 'notes', 60, 1),
  run('2026-11-04T0310', 'rejected', 30, 1),
]

describe('lab progress', () => {
  it('reads a run stamp as UTC', () => {
    expect(stampDate('2026-11-04T0310').toISOString()).toBe('2026-11-04T03:10:00.000Z')
  })

  it('shares the measured runs of an outcome after which the search moved on', () => {
    const moved = { progressed: true, hours: 1.5, seconds: 28.5 }
    const stuck = { progressed: false, hours: null, seconds: 0 }
    const runs = [
      { ...RUNS[0], progress: moved },
      { ...RUNS[0], progress: stuck },
      { ...RUNS[0], progress: null },
    ]
    expect(progressShare(runs, 'deployed')).toEqual({ share: 0.5, measured: 2 })
    expect(progressShare(runs, 'rejected')).toBeNull()
    expect(progressLine(moved)).toBe('The search moved on 1.5 h later and reached 28.5 s further.')
    expect(progressLine({ ...moved, seconds: -2 })).toBe('The search moved on 1.5 h later and ran 2.0 s faster.')
    expect(progressLine(stuck)).toBe('The search was still stuck when the next lab run started.')
  })
})

describe('times in the viewer zone', () => {
  it('show a run stamp in the zone of the page viewer', () => {
    expect(timeIn('UTC', stampDate('2026-11-05T0240'))).toBe('Nov 5, 02:40 UTC')
    expect(timeIn('Africa/Johannesburg', stampDate('2026-11-05T0240'))).toBe('Nov 5, 04:40 GMT+2')
    expect(reportTitle('2026-11-05T0240.md')).toMatch(/^Nov 5, \d{2}:\d{2} /)
  })

  it('count a late run on the viewer day it happened', () => {
    expect(dayKeyIn('Africa/Johannesburg', stampDate('2026-11-04T2350'))).toBe('2026-11-05')
  })
})

describe('report of a run', () => {
  it('is the report written during the run, preferring the one closest to its start', () => {
    const reports = [{ name: '2026-11-03T0240.md' }, { name: '2026-11-03T0300.md' }, { name: '2026-11-04T1824.md' }]
    expect(reportOf(run('2026-11-03T0240', 'notes', 20, 1), reports)?.name).toBe('2026-11-03T0240.md')
    expect(reportOf(run('2026-11-04T1820', 'notes', 15, 1), reports)?.name).toBe('2026-11-04T1824.md')
    expect(reportOf(run('2026-11-05T1000', 'notes', 15, 1), reports)).toBeNull()
  })
})
