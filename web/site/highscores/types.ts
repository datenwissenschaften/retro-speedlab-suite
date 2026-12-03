import type { Board } from '@shared/highscores'

export interface Season {
  season: string
  starts: string
  ends: string
  boards: Board[]
}
