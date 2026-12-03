import type { DropoffLevel, LevelComparison } from './types'

export const ENOUGH_RUNS = 20

export const dropoffName = (level: { level_index: number; level: string | null }) =>
  level.level === null ? `Level ${level.level_index + 1}` : level.level

export const hardestLevel = (levels: DropoffLevel[]) =>
  levels.reduce<DropoffLevel | null>(
    (worst, level) => (worst === null || level.ended_share > worst.ended_share ? level : worst),
    null,
  )

export const timedLevels = (levels: DropoffLevel[]): LevelComparison[] =>
  levels
    .filter((level) => level.ai_frames !== null && level.human_median_frames !== null)
    .map((level) => ({
      level_index: level.level_index,
      level: level.level,
      ai_frames: level.ai_frames,
      human_best_frames: null,
      human_median_frames: level.human_median_frames,
      humans: level.humans,
    }))
