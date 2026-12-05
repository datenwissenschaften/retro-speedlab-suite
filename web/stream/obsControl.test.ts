import { afterEach, describe, expect, test, vi } from 'vitest'
import { CHECK_INTERVAL_MS, RESTART_PAUSE_MS, createObsControl, type ObsReport, type ObsStudio } from './obsControl'

const FULL_ACCESS = 5
const SECOND_MS = 1000
const MINUTE_MS = 60 * SECOND_MS

const obs = (level: number) => {
  const state = { streaming: true, stops: 0, starts: 0 }
  const studio: ObsStudio = {
    getControlLevel: (callback) => callback(level),
    getStatus: (callback) => callback({ streaming: state.streaming }),
    startStreaming: () => {
      state.streaming = true
      state.starts += 1
    },
    stopStreaming: () => {
      state.streaming = false
      state.stops += 1
    },
  }
  return { state, studio }
}

const controlled = (at: string, level: number) => {
  vi.useFakeTimers()
  vi.setSystemTime(new Date(at))
  const { state, studio } = obs(level)
  const reports: ObsReport['action'][] = []
  const control = createObsControl(studio, (report) => reports.push(report.action))
  control.start()
  return { state, reports }
}

afterEach(() => {
  vi.useRealTimers()
})

describe('Feature: the stream restarts every day at 00:00 UTC', () => {
  test('Scenario: at 00:00 UTC the overlay stops the stream and starts it again after the pause', () => {
    const { state, reports } = controlled('2026-12-05T23:59:55Z', FULL_ACCESS)
    vi.advanceTimersByTime(CHECK_INTERVAL_MS)
    expect(state).toMatchObject({ streaming: false, stops: 1, starts: 0 })
    vi.advanceTimersByTime(RESTART_PAUSE_MS - CHECK_INTERVAL_MS)
    expect(state.starts).toBe(0)
    vi.advanceTimersByTime(CHECK_INTERVAL_MS)
    expect(state).toMatchObject({ streaming: true, stops: 1, starts: 1 })
    expect(reports).toEqual(['watching', 'stopped', 'started'])
  })

  test('Scenario: the restart runs once a day', () => {
    const { state } = controlled('2026-12-05T23:59:55Z', FULL_ACCESS)
    vi.advanceTimersByTime(23 * 60 * MINUTE_MS)
    expect(state.stops).toBe(1)
    vi.advanceTimersByTime(2 * 60 * MINUTE_MS)
    expect(state.stops).toBe(2)
  })

  test('Scenario: a check that comes late after midnight still restarts the stream', () => {
    const { state } = controlled('2026-12-05T23:59:55Z', FULL_ACCESS)
    vi.setSystemTime(new Date('2026-12-06T00:03:00Z'))
    vi.advanceTimersByTime(CHECK_INTERVAL_MS)
    expect(state.stops).toBe(1)
  })

  test('Scenario: an overlay opened after midnight waits for the next midnight', () => {
    const { state } = controlled('2026-12-06T00:00:30Z', FULL_ACCESS)
    vi.advanceTimersByTime(10 * MINUTE_MS)
    expect(state.stops).toBe(0)
  })

  test('Scenario: a stream that stopped is started again', () => {
    const { state, reports } = controlled('2026-12-05T12:00:00Z', FULL_ACCESS)
    state.streaming = false
    vi.advanceTimersByTime(CHECK_INTERVAL_MS)
    expect(state).toMatchObject({ streaming: true, starts: 1 })
    expect(reports).toEqual(['watching', 'started'])
  })

  test('Scenario: without Full access to OBS the overlay only says it cannot control the stream', () => {
    const { state, reports } = controlled('2026-12-05T23:59:55Z', 1)
    state.streaming = false
    vi.advanceTimersByTime(MINUTE_MS)
    expect(state).toMatchObject({ stops: 0, starts: 0 })
    expect(reports).toEqual(['blocked'])
  })
})
