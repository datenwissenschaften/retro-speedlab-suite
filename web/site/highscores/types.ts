import type { Board } from '@shared/highscores'

export interface Credit {
  name: string
  won: number
  boards: number
}

export interface Season {
  season: string
  starts: string
  ends: string
  boards: Board[]
  champion: Credit | null
}
