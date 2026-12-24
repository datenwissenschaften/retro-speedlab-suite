import type { Board } from '@shared/highscores'
import type { BoardPoint, Side } from './types'

const FRAME_RATE = 60
export const AI_COLOR = '#3987e5'
export const HUMAN_COLOR = '#d95926'

export const frameSeconds = (frames: number) => frames / FRAME_RATE

const SEMVER = /^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$/

export const boardLine = (version: string) => {
  const parts = SEMVER.exec(version)
  if (parts === null) throw new Error(`The game version ${version} is not MAJOR.MINOR.PATCH`)
  return `${parts[1]}.${parts[2]}`
}

export const onBoard = (point: BoardPoint, version: string) =>
  point.side === 'ai' || (point.version !== null && boardLine(point.version) === boardLine(version))

export const sideSeries = (points: BoardPoint[], side: Side, version: string) =>
  points
    .filter((point) => point.side === side && onBoard(point, version))
    .map((point) => ({
      time: Date.parse(point.at),
      frames: point.frames,
      seconds: frameSeconds(point.frames),
      holder: point.holder,
    }))
    .sort((one, other) => one.time - other.time)

export const boardTotals = (boards: Board[]) => ({
  aiRecords: boards.filter((board) => board.entries.some((entry) => entry.ai)).length,
  humanRuns: boards.reduce((sum, board) => sum + board.humans, 0),
})

const NICE_SECONDS = [0.5, 1, 2, 5, 10, 15, 30, 60, 120, 300, 600, 900, 1800, 3600]

export const niceTicks = (low: number, high: number, count: number) => {
  const wanted = (high - low) / count
  const found = NICE_SECONDS.find((step) => step >= wanted)
  const step = found === undefined ? NICE_SECONDS[NICE_SECONDS.length - 1] : found
  const first = Math.floor(low / step) * step
  return Array.from({ length: Math.ceil((high - first) / step) + 1 }, (_, index) => first + index * step)
}
