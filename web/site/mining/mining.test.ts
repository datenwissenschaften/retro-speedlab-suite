import { describe, expect, it } from 'vitest'
import { boardLine, boardTotals, niceTicks, sideSeries } from './mining'
import type { BoardPoint } from './types'

describe('mining', () => {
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

  it('totals the AI records and human runs on the boards', () => {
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
