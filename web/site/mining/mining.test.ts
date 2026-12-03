import { describe, expect, it } from 'vitest'
import {
  boardLine,
  boardTotals,
  lastReplay,
  levelRows,
  niceTicks,
  positionGrid,
  ramGrid,
  rampColor,
  shrinkRows,
  sideSeries,
  sideTotals,
} from './mining'
import type { BoardPoint, LevelSegment, Verification } from './types'

const piece = (segment: number, level: string, frames: number): LevelSegment => ({
  segment,
  level,
  entered: level,
  reached: level,
  won: false,
  first_frame: 0,
  frames,
  share: frames / 100,
  identical: true,
})

const stats = (side: Verification['side'], verified: number, at: string): Verification => ({
  game: 'comet_courier',
  side,
  replays: verified + 1,
  verified,
  rejected: 1,
  unserved: 0,
  no_inputs: 0,
  last_replayed_at: at,
})

describe('mining', () => {
  it('sums the pieces of a level in run order', () => {
    const rows = levelRows([piece(2, 'Stage 2', 30), piece(0, 'Stage 1', 50), piece(1, 'Stage 1', 20)])
    expect(rows.map((row) => [row.level, row.frames, row.pieces.length])).toEqual([
      ['Stage 1', 70, 2],
      ['Stage 2', 30, 1],
    ])
  })

  it('takes the newest point of a level as its record', () => {
    const point = (at: string, frames: number) => ({ level: 'Stage 1', position: 1, at, frames, first_frames: 900 })
    const [row] = shrinkRows([point('2026-11-15T12:00:00Z', 700), point('2026-11-15T10:00:00Z', 800)])
    expect([row.first, row.now, row.steps.length]).toEqual([900, 700, 2])
  })

  it('spans the cells of one level', () => {
    const cell = (cell_x: number, cell_y: number, frames: number) => ({
      level: 'Stage 1',
      cell_x,
      cell_y,
      cell_pixels: 16,
      frames,
    })
    const grid = positionGrid([cell(3, 2, 5), cell(7, 4, 9)], 'Stage 1')
    expect(grid && [grid.columns, grid.rows, grid.most]).toEqual([5, 3, 9])
    expect(positionGrid([cell(3, 2, 5)], 'Stage 2')).toBeNull()
  })

  it('shares a level frames per RAM value', () => {
    const cells = [
      { level: 'Stage 1', label: 'Heat', value: 0, width: 4, frames: 30 },
      { level: 'Stage 1', label: 'Heat', value: 4, width: 4, frames: 10 },
    ]
    const grid = ramGrid(cells, 'Heat', ['Stage 1'])
    expect(grid.columns).toEqual([
      { value: 0, width: 4 },
      { value: 4, width: 4 },
    ])
    expect(grid.rows[0].total).toBe(40)
  })

  it('ramps from dark to light blue', () => {
    expect(rampColor(0)).toBe('rgb(24, 79, 149)')
    expect(rampColor(1)).toBe('rgb(205, 226, 251)')
  })

  it('keeps humans of the current board line only, across its patches', () => {
    const point = (side: BoardPoint['side'], version: string | null, frames: number): BoardPoint => ({
      side,
      holder: side,
      version,
      at: '2026-11-15T12:00:00Z',
      frames,
    })
    const points = [
      point('human', '1.1.0', 9000),
      point('human', '1.2.0', 8000),
      point('human', '1.2.3', 7500),
      point('human', '2.2.0', 7400),
      point('ai', null, 7000),
    ]
    expect(sideSeries(points, 'human', '1.2.1').map((entry) => entry.frames)).toEqual([8000, 7500])
    expect(sideSeries(points, 'ai', '1.2.0').map((entry) => entry.seconds)).toEqual([7000 / 60])
  })

  it('names the board line of a strict semantic version', () => {
    expect(['2.0.0', '2.0.17', '10.3.1'].map(boardLine)).toEqual(['2.0', '2.0', '10.3'])
    for (const version of ['2.0', '2.0.0.1', 'v2.0.0', '02.0.0', '2.0.0-rc1', ''])
      expect(() => boardLine(version)).toThrow('is not MAJOR.MINOR.PATCH')
  })

  it('totals the replays per side', () => {
    const rows = [stats('ai', 2, '2026-11-15T03:40:00Z'), stats('human', 0, '2026-11-15T03:45:00Z')]
    expect(sideTotals(rows, 'ai')).toEqual({ games: 1, replays: 3, verified: 2, rejected: 1 })
    expect(lastReplay(rows)).toEqual(new Date('2026-11-15T03:45:00Z'))
    expect(lastReplay([])).toBeNull()
    const board = (humans: number, ai: boolean) => ({
      game: 'comet_courier',
      title: 'Comet Courier',
      version: '1.2.0',
      released: '2026-11-14',
      frame_rate: 60,
      humans,
      entries: ai ? [{ place: 1, name: 'RetroSpeedLab AI', ai: true, frames: 8173, seconds: 136.2 }] : [],
      ai_splits: [],
    })
    expect(boardTotals([board(1, true), board(0, true), board(2, false)])).toEqual({ aiRecords: 2, humanRuns: 3 })
  })

  it('ticks on clean seconds', () => {
    expect(niceTicks(122.6, 165, 4)).toEqual([120, 135, 150, 165])
    expect(niceTicks(0, 34.5, 4)).toEqual([0, 10, 20, 30, 40])
  })
})
