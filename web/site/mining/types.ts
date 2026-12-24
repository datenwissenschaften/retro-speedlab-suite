export type Side = 'human' | 'ai'
type ReplayStatus = 'verified' | 'rejected' | 'unserved' | 'no_inputs' | 'pending'

export interface BoardPoint {
  side: Side
  holder: string
  version: string | null
  at: string
  frames: number
}

export interface HumanRun {
  version: string
  name: string
  frames: number
  seconds: number
  set_at: string
  place: number
  ai_frames: number | null
  gap_frames: number | null
  status: ReplayStatus
}

export interface LevelComparison {
  level_index: number
  level: string | null
  ai_frames: number | null
  human_best_frames: number | null
  human_median_frames: number | null
  humans: number
}

interface Verification {
  game: string
  side: Side
  replays: number
  verified: number
  rejected: number
  unserved: number
  no_inputs: number
  last_replayed_at: string
}

export interface HumansVsAi {
  game: string
  board_history: BoardPoint[]
  humans: HumanRun[]
  splits: LevelComparison[]
  verification: Verification[]
}

export interface DropoffLevel {
  level_index: number
  level: string | null
  reached: number
  ended: number
  ended_share: number
  human_median_frames: number | null
  ai_frames: number | null
  humans: number
}

export interface HumanDropoff {
  game: string
  runs: number
  won: number
  enough: boolean
  since: string | null
  levels: DropoffLevel[]
}
