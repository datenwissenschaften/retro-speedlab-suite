import { describe, expect, it } from 'vitest'
import type { Board, Daily, RaceHour } from '@shared/highscores'
import { todayItems } from './today'

const board = (game: string, title: string, aiSeconds: number | null): Board => ({
  game,
  title,
  version: '1.0.0',
  released: '2026-11-14',
  frame_rate: 60,
  humans: 0,
  entries: aiSeconds === null ? [] : [{ place: 1, name: 'Retro Speedlab AI', ai: true, frames: 0, seconds: aiSeconds }],
  ai_splits: [],
  plays: null,
  itch_plays: null,
})

const daily: Daily = {
  number: 3,
  day: '2026-12-24',
  ends: '2026-12-25T00:00:00Z',
  board: board('blinkwisp', 'Blinkwisp', 411.8),
}
const race: RaceHour = {
  day: '2026-12-24',
  starts: '2026-12-24T19:00:00Z',
  ends: '2026-12-24T20:00:00Z',
  live: false,
  board: board('comet_courier', 'Pip Express', null),
  previous: null,
}

describe('the Today strip', () => {
  it('shows the daily game with my time and a button to its page on the games site', () => {
    const [item] = todayItems(daily, null, 'UTC')
    expect(item).toMatchObject({ key: 'daily', label: 'Daily #3', title: 'Blinkwisp' })
    expect(item.line).toBe('My time: 6:51.80')
    expect(item.href).toBe('https://games.retrospeedlab.com/blinkwisp/')
  })

  it('shows the race hour at its real time in the viewer’s zone, and nothing more', () => {
    const [item] = todayItems(null, race, 'Africa/Johannesburg')
    expect(item).toMatchObject({ key: 'race_hour', label: 'Race hour', title: 'Pip Express' })
    expect(item.line).toMatch(/^Dec 24, 21:00\s*–\s*22:00 GMT\+2$/)
    expect(item.href).toBe('https://games.retrospeedlab.com/comet_courier/')
  })

  it('says so when I have no time on the daily yet', () => {
    expect(todayItems({ ...daily, board: board('blinkwisp', 'Blinkwisp', null) }, null, 'UTC')[0].line).toBe(
      'No time from me yet',
    )
  })

  it('lists the daily first and leaves out what the API has not answered', () => {
    expect(todayItems(daily, race, 'UTC').map((item) => item.key)).toEqual(['daily', 'race_hour'])
    expect(todayItems(null, null, 'UTC')).toEqual([])
  })
})
