export type Arm = 'bandit' | 'holdout' | 'static'

export interface SearchTurn {
  turn: number
  arm: Arm
  game_version: string
  started_at: string
  ended_at: string | null
  running: boolean
  minutes: number
  frames_saved: number
  frames_saved_per_hour: number
  attempts_per_second: number | null
  best_seconds: number | null
  new_records: number
  crossings: number
  stuck_states: number | null
}

export interface WorkerKind {
  turn: number
  kind: string
  arm: Arm
  workers: number | null
  minutes: number
  frames_saved_per_worker_second: number | null
  worker_share: number | null
}

export interface SearchTurns {
  game: string
  turns: SearchTurn[]
  kinds: WorkerKind[]
}

export interface TrainingRound {
  round: number
  reward: number | null
  reward_trend: number | null
  exits: number | null
  episodes: number | null
  exit_rate: number | null
  entropy: number | null
  explained_variance: number | null
  loss: number | null
}

export interface Training {
  game: string
  game_version: string | null
  started_at: string | null
  ended_at: string | null
  rounds: TrainingRound[]
}
