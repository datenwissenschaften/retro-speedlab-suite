import { describe, expect, test, vi } from 'vitest'
import { createJingle } from './jingle'

const player = (paused: boolean) => ({ paused, currentTime: 9, play: vi.fn(() => Promise.resolve()) })

describe('Feature: a new record plays the jingle on stream', () => {
  test('Scenario: a record plays the jingle from the start', () => {
    const audio = player(true)
    createJingle(audio, vi.fn())()
    expect(audio.currentTime).toBe(0)
    expect(audio.play).toHaveBeenCalledOnce()
  })

  test('Scenario: a second record while the jingle plays keeps the jingle going', () => {
    const audio = player(false)
    createJingle(audio, vi.fn())()
    expect(audio.currentTime).toBe(9)
    expect(audio.play).not.toHaveBeenCalled()
  })

  test('Scenario: a jingle the browser refuses is reported', async () => {
    const refused = new Error('autoplay refused')
    const audio = { ...player(true), play: vi.fn(() => Promise.reject(refused)) }
    const failed = vi.fn()
    createJingle(audio, failed)()
    await vi.waitFor(() => expect(failed).toHaveBeenCalledWith(refused))
  })
})
