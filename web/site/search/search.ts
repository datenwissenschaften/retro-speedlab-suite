import { AI_COLOR, FIRST_COLOR, HUMAN_COLOR } from '@/mining/mining'
import type { Arm, SearchTurn, TrainingRound, WorkerKind } from './types'

const ARMS: { arm: Arm; name: string; color: string }[] = [
  { arm: 'bandit', name: 'Bandit split', color: AI_COLOR },
  { arm: 'holdout', name: 'Held-out static split', color: HUMAN_COLOR },
  { arm: 'static', name: 'Static split', color: FIRST_COLOR },
]

const KIND_NAMES: Record<string, string> = {
  scout: 'Scouts',
  backtracker: 'Backtrackers',
  'beam-scout': 'Beam scouts',
  'vision-scout': 'Vision scouts',
  polisher: 'Polishers',
}

const NICE_STEPS = [1, 2, 5, 10]

export const valueTicks = (low: number, high: number, count: number) => {
  const rough = Math.max(high - low, Number.EPSILON) / count
  const power = 10 ** Math.floor(Math.log10(rough))
  const step = (NICE_STEPS.find((nice) => nice * power >= rough) ?? 10) * power
  const first = Math.floor(low / step) * step
  return Array.from({ length: Math.ceil((high - first) / step) + 1 }, (_, index) => first + index * step)
}

export const kindName = (kind: string) => (kind in KIND_NAMES ? KIND_NAMES[kind] : kind)

export const armOf = (arm: Arm) => ARMS.find((item) => item.arm === arm) ?? ARMS[ARMS.length - 1]

export const usedArms = (turns: SearchTurn[]) => ARMS.filter((item) => turns.some((turn) => turn.arm === item.arm))

export const finished = (turns: SearchTurn[]) => turns.filter((turn) => !turn.running)

export const meanRate = (turns: SearchTurn[]) =>
  turns.length ? turns.reduce((total, turn) => total + turn.frames_saved_per_hour, 0) / turns.length : null

export interface KindRate {
  kind: string
  rate: number
  share: number
  turns: number
}

export const kindRates = (kinds: WorkerKind[]): KindRate[] => {
  const grouped = new Map<string, WorkerKind[]>()
  for (const item of kinds) {
    if (item.frames_saved_per_worker_second === null || item.worker_share === null) continue
    grouped.set(item.kind, [...(grouped.get(item.kind) ?? []), item])
  }
  return [...grouped.entries()]
    .map(([kind, items]) => {
      const weight = items.reduce((total, item) => total + (item.worker_share ?? 0) * item.minutes, 0)
      const saved = items.reduce(
        (total, item) => total + (item.frames_saved_per_worker_second ?? 0) * (item.worker_share ?? 0) * item.minutes,
        0,
      )
      const minutes = items.reduce((total, item) => total + item.minutes, 0)
      return { kind, rate: weight ? saved / weight : 0, share: weight / minutes, turns: items.length }
    })
    .sort((one, other) => other.rate - one.rate)
}

export interface RewardPoint {
  round: number
  reward: number
  trend: number
}

export const rewardPoints = (rounds: TrainingRound[]): RewardPoint[] =>
  rounds.flatMap((round) =>
    round.reward === null || round.reward_trend === null
      ? []
      : [{ round: round.round, reward: round.reward, trend: round.reward_trend }],
  )

export const latestOf = (rounds: TrainingRound[], field: 'exit_rate' | 'entropy' | 'explained_variance') =>
  [...rounds].reverse().find((round) => round[field] !== null)?.[field] ?? null
