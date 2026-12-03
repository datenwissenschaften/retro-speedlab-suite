import { searchLine } from '@/speedrun/speedrun'
import type { GameSpeedrun } from '@shared/types'
import type { LabRunSummary } from '@shared/types'
import type { LabGame } from './types'

export interface TrackerRow {
  game: LabGame
  speedrun: GameSpeedrun | null
  latestRun: LabRunSummary | null
}

export const currentGoal = (speedrun: GameSpeedrun | null) =>
  speedrun === null ? 'Not searched yet' : searchLine(speedrun)
