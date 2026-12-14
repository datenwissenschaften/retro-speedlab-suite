import { stopwatch } from '@shared/runtime'
import { rotated, type GameEntry, type RunSummary } from './intermission'

const UP_NEXT = 3

export interface QueuedReplay {
  slug: string
  title: string
  run: RunSummary
}

// shortcut: a reel game without a replay video is skipped on air but still listed; check videos if that shows up.
export const upNext = (reel: readonly string[], shown: string, games: readonly GameEntry[]): QueuedReplay[] =>
  rotated(reel, reel.indexOf(shown) + 1)
    .filter((slug) => slug !== shown)
    .flatMap((slug) => {
      const game = games.find((entry) => entry.slug === slug)
      return game === undefined || game.run === null ? [] : [{ slug, title: game.title, run: game.run }]
    })
    .slice(0, UP_NEXT)

export const queuedResult = (run: RunSummary) =>
  run.won ? stopwatch(run.seconds) : `${run.levels_cleared} of ${run.levels} levels`
