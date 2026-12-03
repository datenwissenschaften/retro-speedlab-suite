import { words } from '@shared/naming'
import type { Ranking } from '@shared/ranking'
import { shareFactor } from './ranking'

export type SceneName = 'run' | 'search' | 'compare' | 'lab' | 'intermission'

const SCENE_LABELS: Record<SceneName, string> = {
  run: 'The run',
  search: 'Search cam',
  compare: 'Before / after',
  lab: 'Lab',
  intermission: 'Intermission',
}

export const SEARCH_CAM_MS = 60000
export const FULL_RUN = 'Full run'

export const searchCamDuration = (ranking: Ranking) => SEARCH_CAM_MS * shareFactor(ranking, 'search')

export const sceneLabel = (scene: SceneName, part: string | null) =>
  scene === 'run' && part !== null && part !== FULL_RUN ? `Best · ${words(part)}` : SCENE_LABELS[scene]

export interface Cue {
  now: number
  movie: boolean
  attempts: boolean
  lab: boolean
  compare: string | null
  ended: boolean
  intermission: boolean
  searchCamMs: number
}

export interface Direction {
  scene: SceneName
  since: number
  compare: string | null
}

export const firstDirection = (now: number): Direction => ({
  scene: 'search',
  since: now - SEARCH_CAM_MS,
  compare: null,
})

export const direct = (direction: Direction, cue: Cue): Direction => {
  const cut = (scene: SceneName): Direction => ({ ...direction, scene, since: cue.now })
  if (cue.intermission) return direction.scene === 'intermission' ? direction : cut('intermission')
  if (direction.scene === 'compare' && !cue.ended) return direction
  if (cue.compare !== null && cue.compare !== direction.compare) return { ...cut('compare'), compare: cue.compare }
  if (cue.lab) return direction.scene === 'lab' ? direction : cut('lab')
  if (!cue.movie)
    return direction.scene === 'search' ? direction : { ...cut('search'), since: cue.now - cue.searchCamMs }
  if (direction.scene === 'run') return cue.ended && cue.attempts ? cut('search') : direction
  if (direction.scene === 'search' && cue.attempts && cue.now - direction.since < cue.searchCamMs) return direction
  return cut('run')
}
