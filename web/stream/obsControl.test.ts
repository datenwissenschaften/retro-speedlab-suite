import { afterEach, describe, expect, test, vi } from 'vitest'
import {
  CHECK_INTERVAL_MS,
  OFFLINE_RECONNECT_MINUTES,
  RECONNECT_RETRY_MS,
  RESTART_PAUSE_MS,
  createObsControl,
  type ObsReport,
  type ObsStudio,
} from './obsControl'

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
  const twitch: { offlineMinutes: number | null } = { offlineMinutes: null }
  const reports: ObsReport['action'][] = []
  const control = createObsControl(
    studio,
    (report) => reports.push(report.action),
    async () => twitch.offlineMinutes,
  )
  control.start()
  return { state, reports, twitch }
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

describe('Feature: a stream Twitch does not show is reconnected', () => {
  test('Scenario: OBS sends but Twitch has not shown the channel for 10 min, so the overlay reconnects it', async () => {
    const { state, reports, twitch } = controlled('2026-12-05T12:00:00Z', FULL_ACCESS)
    twitch.offlineMinutes = OFFLINE_RECONNECT_MINUTES
    await vi.advanceTimersByTimeAsync(CHECK_INTERVAL_MS)
    expect(state).toMatchObject({ streaming: false, stops: 1 })
    await vi.advanceTimersByTimeAsync(RESTART_PAUSE_MS)
    expect(state).toMatchObject({ streaming: true, starts: 1 })
    expect(reports).toEqual(['watching', 'reconnecting', 'started'])
  })

  test('Scenario: a short gap on Twitch leaves the stream alone', async () => {
    const { state, twitch } = controlled('2026-12-05T12:00:00Z', FULL_ACCESS)
    twitch.offlineMinutes = OFFLINE_RECONNECT_MINUTES - 1
    await vi.advanceTimersByTimeAsync(10 * MINUTE_MS)
    expect(state.stops).toBe(0)
  })

  test('Scenario: without a Twitch reading the overlay never reconnects', async () => {
    const { state } = controlled('2026-12-05T12:00:00Z', FULL_ACCESS)
    await vi.advanceTimersByTimeAsync(60 * MINUTE_MS)
    expect(state.stops).toBe(0)
  })

  test('Scenario: while Twitch still does not list the channel the overlay retries only every 30 min', async () => {
    const { state, twitch } = controlled('2026-12-05T12:00:00Z', FULL_ACCESS)
    twitch.offlineMinutes = 60
    await vi.advanceTimersByTimeAsync(RECONNECT_RETRY_MS)
    expect(state.stops).toBe(1)
    await vi.advanceTimersByTimeAsync(CHECK_INTERVAL_MS)
    expect(state.stops).toBe(2)
  })
})
