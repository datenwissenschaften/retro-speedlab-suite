import { describe, expect, it } from 'vitest'
import { armOf, finished, kindName, kindRates, latestOf, meanRate, rewardPoints, usedArms, valueTicks } from './search'
import type { Arm, SearchTurn, TrainingRound, WorkerKind } from './types'

const turn = (index: number, arm: Arm, rate: number, running: boolean): SearchTurn => ({
  turn: index,
  arm,
  game_version: '1.4.0',
  started_at: '2026-11-21T10:00:00Z',
  ended_at: running ? null : '2026-11-21T12:00:00Z',
  running,
  minutes: 120,
  frames_saved: rate * 2,
  frames_saved_per_hour: rate,
  attempts_per_second: 4,
  best_seconds: 300,
  new_records: 0,
  crossings: 10,
  stuck_states: 1,
})

const kind = (name: string, rate: number | null, share: number, minutes: number): WorkerKind => ({
  turn: 1,
  kind: name,
  arm: 'bandit',
  workers: 2,
  minutes,
  frames_saved_per_worker_second: rate,
  worker_share: share,
})

const round = (index: number, reward: number | null, entropy: number | null): TrainingRound => ({
  round: index,
  reward,
  reward_trend: reward,
  exits: 1,
  episodes: 4,
  exit_rate: 0.25,
  entropy,
  explained_variance: 0.5,
  loss: 0.1,
})

describe('search turns', () => {
  it('averages the finished turns and keeps the arms in their fixed order', () => {
    const turns = [turn(1, 'holdout', 100, false), turn(2, 'bandit', 300, false), turn(3, 'bandit', 50, true)]
    expect(meanRate(finished(turns))).toBe(200)
    expect(meanRate([])).toBeNull()
    expect(usedArms(turns).map((item) => item.arm)).toEqual(['bandit', 'holdout'])
    expect(armOf('static').name).toBe('Static split')
  })

  it('weights each kind by its share of the worker time and ranks the best first', () => {
    const rates = kindRates([
      kind('scout', 0.01, 0.5, 60),
      kind('scout', 0.04, 0.5, 180),
      kind('polisher', 0.05, 0.25, 120),
      kind('beam-scout', null, 0.25, 120),
    ])
    expect(rates.map((item) => item.kind)).toEqual(['polisher', 'scout'])
    expect(rates[1].rate).toBeCloseTo(0.0325)
    expect(rates[1].share).toBeCloseTo(0.5)
    expect(kindName('beam-scout')).toBe('Beam scouts')
  })
})

describe('training rounds', () => {
  it('plots only rounds with a reward and reads the newest value of a signal', () => {
    const rounds = [round(1, 10, 1.2), round(2, null, 1.1), round(3, 30, null)]
    expect(rewardPoints(rounds).map((point) => point.round)).toEqual([1, 3])
    expect(latestOf(rounds, 'entropy')).toBe(1.1)
  })
})

describe('value ticks', () => {
  it('steps by one, two or five times a power of ten and covers the range', () => {
    expect(valueTicks(0, 1665, 4)).toEqual([0, 500, 1000, 1500, 2000])
    expect(valueTicks(-85, 2274, 5)).toEqual([-500, 0, 500, 1000, 1500, 2000, 2500])
  })
})
