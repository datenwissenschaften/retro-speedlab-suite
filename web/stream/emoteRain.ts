import type { Rain } from './types'

const DROPS = 48
const FRESH_MS = 30000
const DELAY_SPREAD_MS = 4000
const FALL_MIN_MS = 2500
const FALL_SPREAD_MS = 2500
const FULL_WIDTH = 100

export const RAIN_MS = DELAY_SPREAD_MS + FALL_MIN_MS + FALL_SPREAD_MS

export interface Drop {
  key: string
  emote: string
  left: number
  delayMs: number
  fallMs: number
}

export const rainDrops = (rain: Rain, random: () => number): Drop[] =>
  Array.from({ length: DROPS }, (_, index) => ({
    key: `${rain.id}-${index}`,
    emote: rain.emotes[index % rain.emotes.length],
    left: random() * FULL_WIDTH,
    delayMs: random() * DELAY_SPREAD_MS,
    fallMs: FALL_MIN_MS + random() * FALL_SPREAD_MS,
  }))

export const freshRains = (rains: Rain[], seen: Set<string>, now: number) =>
  rains.filter((rain) => !seen.has(rain.id) && now - Date.parse(rain.at) < FRESH_MS)
