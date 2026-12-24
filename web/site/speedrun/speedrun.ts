import { stopwatch } from '@shared/runtime'
import { levelRows, levelsBeaten, searchedState } from '@shared/speedrun'
import type { GameSpeedrun, Speedrun } from '@shared/types'

export const progressLine = (run: Speedrun) =>
  run.won ? `Beaten from power-on in ${stopwatch(run.seconds)}` : `${levelsBeaten(run)} levels cleared`

export const fullRunVideo = (run: GameSpeedrun) => (run.won ? run.run_video : null)

export const bestAttemptVideo = (run: GameSpeedrun) => (fullRunVideo(run) === null ? run.movie_video : null)

export const savedLine = (seconds: number) => `−${seconds.toFixed(2)} s since its first clear`

export const splitRows = (run: Speedrun, searching: boolean) => levelRows(run, searching ? searchedState(run) : null)
