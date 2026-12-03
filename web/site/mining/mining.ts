import type { Board } from '@shared/highscores'
import type { BoardPoint, LevelPoint, LevelSegment, PositionCell, RamCell, Side, Verification } from './types'

export const FRAME_RATE = 60
export const AI_COLOR = '#3987e5'
export const HUMAN_COLOR = '#d95926'
export const FIRST_COLOR = '#898781'
const RAMP = ['#184f95', '#1c5cab', '#2a78d6', '#3987e5', '#5598e7', '#86b6ef', '#b7d3f6', '#cde2fb']
const HEX = 16
const CHANNELS = [1, 3, 5]
const CHANNEL_DIGITS = 2

export const frameSeconds = (frames: number) => frames / FRAME_RATE

export interface LevelRow {
  level: string
  frames: number
  share: number
  pieces: LevelSegment[]
}

export const levelRows = (segments: LevelSegment[]): LevelRow[] => {
  const ordered = [...segments].sort((one, other) => one.segment - other.segment)
  const levels = [...new Set(ordered.map((piece) => piece.level))]
  return levels.map((level) => {
    const pieces = ordered.filter((piece) => piece.level === level)
    return {
      level,
      frames: pieces.reduce((sum, piece) => sum + piece.frames, 0),
      share: pieces.reduce((sum, piece) => sum + piece.share, 0),
      pieces,
    }
  })
}

export interface ShrinkRow {
  level: string
  first: number
  now: number
  steps: { at: string; frames: number }[]
}

export const shrinkRows = (history: LevelPoint[]): ShrinkRow[] => {
  const levels = [...new Set(history.map((point) => point.level))]
  return levels
    .map((level) => history.filter((point) => point.level === level))
    .sort((one, other) => one[0].position - other[0].position)
    .map((points) => {
      const ordered = [...points].sort((one, other) => Date.parse(one.at) - Date.parse(other.at))
      const latest = ordered[ordered.length - 1]
      return {
        level: latest.level,
        first: latest.first_frames,
        now: latest.frames,
        steps: ordered.map((point) => ({ at: point.at, frames: point.frames })),
      }
    })
}

const channels = (hex: string) => CHANNELS.map((start) => parseInt(hex.slice(start, start + CHANNEL_DIGITS), HEX))

export const rampColor = (share: number) => {
  const position = Math.min(1, Math.max(0, share)) * (RAMP.length - 1)
  const low = Math.floor(position)
  const high = Math.min(RAMP.length - 1, low + 1)
  const [from, to] = [channels(RAMP[low]), channels(RAMP[high])]
  const mixed = from.map((value, index) => Math.round(value + (to[index] - value) * (position - low)))
  return `rgb(${mixed.join(', ')})`
}

export const logShare = (frames: number, most: number) => Math.log1p(frames) / Math.log1p(Math.max(1, most))

export const levelsOf = (cells: { level: string }[], order: string[]) => {
  const present = new Set(cells.map((cell) => cell.level))
  return order.filter((level) => present.has(level))
}

export interface Grid {
  cells: PositionCell[]
  columns: number
  rows: number
  left: number
  top: number
  pixels: number
  most: number
}

export const positionGrid = (cells: PositionCell[], level: string): Grid | null => {
  const shown = cells.filter((cell) => cell.level === level)
  if (!shown.length) return null
  const left = Math.min(...shown.map((cell) => cell.cell_x))
  const top = Math.min(...shown.map((cell) => cell.cell_y))
  return {
    cells: shown,
    columns: Math.max(...shown.map((cell) => cell.cell_x)) - left + 1,
    rows: Math.max(...shown.map((cell) => cell.cell_y)) - top + 1,
    left,
    top,
    pixels: shown[0].cell_pixels,
    most: Math.max(...shown.map((cell) => cell.frames)),
  }
}

interface RamColumn {
  value: number
  width: number
}

export interface RamGrid {
  label: string
  columns: RamColumn[]
  rows: { level: string; total: number; frames: Map<number, number> }[]
}

export const ramGrid = (cells: RamCell[], label: string, levels: string[]): RamGrid => {
  const shown = cells.filter((cell) => cell.label === label)
  const widths = new Map(shown.map((cell) => [cell.value, cell.width]))
  const values = [...widths.keys()].sort((one, other) => one - other)
  return {
    label,
    columns: values.map((value) => ({ value, width: widths.get(value) as number })),
    rows: levels.map((level) => {
      const inLevel = shown.filter((cell) => cell.level === level)
      return {
        level,
        total: inLevel.reduce((sum, cell) => sum + cell.frames, 0),
        frames: new Map(inLevel.map((cell) => [cell.value, cell.frames])),
      }
    }),
  }
}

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

export interface SideTotals {
  games: number
  replays: number
  verified: number
  rejected: number
}

export const sideTotals = (stats: Verification[], side: Side): SideTotals => {
  const kept = stats.filter((row) => row.side === side)
  return {
    games: new Set(kept.map((row) => row.game)).size,
    replays: kept.reduce((sum, row) => sum + row.replays, 0),
    verified: kept.reduce((sum, row) => sum + row.verified, 0),
    rejected: kept.reduce((sum, row) => sum + row.rejected, 0),
  }
}

export const boardTotals = (boards: Board[]) => ({
  aiRecords: boards.filter((board) => board.entries.some((entry) => entry.ai)).length,
  humanRuns: boards.reduce((sum, board) => sum + board.humans, 0),
})

export const lastReplay = (stats: Verification[]) =>
  stats.length ? new Date(Math.max(...stats.map((row) => Date.parse(row.last_replayed_at)))) : null

const NICE_SECONDS = [0.5, 1, 2, 5, 10, 15, 30, 60, 120, 300, 600, 900, 1800, 3600]

export const niceTicks = (low: number, high: number, count: number) => {
  const wanted = (high - low) / count
  const found = NICE_SECONDS.find((step) => step >= wanted)
  const step = found === undefined ? NICE_SECONDS[NICE_SECONDS.length - 1] : found
  const first = Math.floor(low / step) * step
  return Array.from({ length: Math.ceil((high - first) / step) + 1 }, (_, index) => first + index * step)
}
