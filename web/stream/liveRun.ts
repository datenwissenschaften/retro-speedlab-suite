import type { GameEntry } from './intermission'
import type { Speedrun } from '@shared/types'

const major = (version: string) => version.split('.')[0]

// a run of an older major has no videos left on the backend, so it would freeze the screen
export const currentLiveRun = (run: Speedrun | null, games: readonly GameEntry[]) => {
  if (run === null || !run.game) return null
  const { id, version } = run.game
  const game = games.find((entry) => entry.slug === id)
  return game !== undefined && major(game.version) === major(version) ? run : null
}
