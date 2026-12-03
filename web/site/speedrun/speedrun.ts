import { words } from '@shared/naming'
import { stopwatch } from '@shared/runtime'
import { levelRows, levelsBeaten, searchedState } from '@shared/speedrun'
import type { Game, GameSpeedrun, Speedrun, Stuck } from '@shared/types'

export const progressLine = (run: Speedrun) =>
  run.won ? `Beaten from power-on in ${stopwatch(run.seconds)}` : `${levelsBeaten(run)} levels cleared`

export const gameLine = (game: Game) => [game.title, game.collection, game.category].filter(Boolean).join(' · ')

export const searchLine = (run: Speedrun) => {
  if (run.won) return 'Shaving frames'
  const state = searchedState(run)
  const goal = run.goals?.[state]
  return goal ? `${words(state)}: ${goal}` : words(state)
}

export const fullRunVideo = (run: GameSpeedrun) => (run.won ? run.run_video : null)

export const bestAttemptVideo = (run: GameSpeedrun) => (fullRunVideo(run) === null ? run.movie_video : null)

export const stuckLine = (stuck: Stuck, since: string) =>
  `Stuck in ${words(stuck.state)} · ${stuck.searches} ${stuck.searches === 1 ? 'try' : 'tries'} · since ${since}`

export const savedLine = (seconds: number) => `−${seconds.toFixed(2)} s since its first clear`

export const splitRows = (run: Speedrun, searching: boolean) => levelRows(run, searching ? searchedState(run) : null)
