import { describe, expect, it } from 'vitest'
import { labStats } from './labStats'
import type { LabRunSummary, Outcome } from './types'

const run = (outcome: Outcome, minutes: number, cost: number): LabRunSummary => ({
  game: 'game',
  stamp: '2026-11-04T1000',
  outcome,
  cost_usd: cost,
  minutes,
  turns: 10,
  subagents: 2,
  commits: 3,
  tool_errors: 1,
  progress: null,
})

const RUNS = [run('deployed', 30, 2), run('notes', 60, 1), run('rejected', 30, 1)]

describe('lab stats', () => {
  it('sums the runs and prices only the shipped ones', () => {
    const stats = labStats(RUNS)
    expect(stats.runs).toBe(3)
    expect(stats.shippedShare).toBeCloseTo(1 / 3)
    expect(stats.hours).toBe(2)
    expect(stats.subagents).toBe(6)
    expect(stats.costPerShipped).toBe(4)
  })

  it('has no cost per shipped change before the first one', () => {
    expect(labStats([RUNS[1]]).costPerShipped).toBeNull()
  })
})
