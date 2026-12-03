export interface GameInsight {
  game: string
  title: string
  won: boolean
  run_seconds: number
  record_seconds: number | null
  levels_cleared: number
  levels: number
  saved_since_first_clear_seconds: number | null
  costliest_level: string | null
  costliest_frames: number | null
  costliest_share: number | null
  hours_searched: number | null
  history_points: number
  last_change_at: string | null
  lab_runs: number
  lab_deployed: number
  lab_minutes: number
  saved_since_yesterday_seconds: number | null
  computed_at: string
}

interface ImprovementPoint {
  hour: string
  seconds: number
}

export interface GameInsightDetail extends GameInsight {
  improvement: ImprovementPoint[]
}

export interface Insights {
  games: GameInsight[]
  computed_at: string | null
}

interface SearchPulse {
  game: string
  attempts_last_hour: number
  attempts_per_minute: number
  crossings_last_hour: number
  frames_saved_last_hour: number
  improvements_last_hour: number
  records_last_hour: number
  last_event_at: string
  updated_at: string
}

interface PolicyPulse {
  game: string
  run: string | null
  round: number
  reward: number
  loss: number | null
  entropy: number | null
  exit_rate: number | null
  rounds_last_hour: number
  reward_mean_last_hour: number
  last_event_at: string
  updated_at: string
}

type LabStep = 'started' | 'judging' | 'finished'

export interface LabStatus {
  game: string
  stamp: string
  kind: LabStep
  outcome: string | null
  commits: number | null
  last_event_at: string
}

interface ChatPulse {
  channel: string
  messages_last_minute: number
  chatters_last_minute: number
  messages_last_hour: number
  most_chatters_in_a_minute: number
  last_event_at: string
  updated_at: string
}

export interface LivePulse {
  search: SearchPulse[]
  policy: PolicyPulse[]
  lab: LabStatus | null
  chat: ChatPulse | null
}
