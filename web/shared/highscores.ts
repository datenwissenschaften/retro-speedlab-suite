export interface BoardEntry {
  place: number
  name: string
  ai: boolean
  frames: number
  seconds: number
}

interface PlayCounts {
  campaign: number
  endless: number
  won: number
}

export interface HumanPlays {
  last_day: PlayCounts
  last_week: PlayCounts
  all_time: PlayCounts
  counted_at: string
}

export interface Board {
  game: string
  title: string
  version: string
  released: string
  frame_rate: number
  humans: number
  entries: BoardEntry[]
  ai_splits: number[]
  plays?: HumanPlays | null
  itch_plays?: HumanPlays | null
}

export interface Winner {
  week: string
  game: string
  title: string
  name: string
  seconds: number
  ai_seconds: number | null
}

export interface Challenge {
  week: string
  starts: string
  ends: string
  board: Board
  previous: Winner | null
}

export interface Daily {
  number: number
  day: string
  ends: string
  board: Board
}

export interface RaceHour {
  day: string
  starts: string
  ends: string
  live: boolean
  board: Board
  previous: Winner | null
}
