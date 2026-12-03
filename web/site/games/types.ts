export interface RunSummary {
  won: boolean
  seconds: number
  levels_cleared: number
  levels: number
  updated_at: string
}

export interface LabGame {
  number: number
  slug: string
  title: string
  version: string
  released: string
  genre: string
  pitch: string
  searching: boolean
  live: boolean
  run: RunSummary | null
}

export type Chapter = 'game' | 'run' | 'search' | 'mined' | 'humans' | 'dropoff' | 'behind'

export type SwitcherLayout = 'cards' | 'list'
