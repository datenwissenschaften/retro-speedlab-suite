interface GameInsight {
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

export interface Insights {
  games: GameInsight[]
  computed_at: string | null
}
