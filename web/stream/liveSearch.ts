import { words } from '@shared/naming'
import type { EngineEvent, Search } from '@shared/types'

const SECOND_MS = 1000
const SECONDS_PER_MINUTE = 60
const compact = new Intl.NumberFormat('en', { notation: 'compact', maximumFractionDigits: 1 })
const whole = new Intl.NumberFormat('en', { maximumFractionDigits: 0 })

export const compactNumber = (value: number) => compact.format(value)

export const wholeNumber = (value: number) => whole.format(value)

const secondsLeft = (search: Search, now: Date) =>
  Math.max(0, Math.ceil((new Date(search.ends_at).getTime() - now.getTime()) / SECOND_MS))

export const countdown = (search: Search, now: Date) => {
  const seconds = secondsLeft(search, now)
  return `${Math.floor(seconds / SECONDS_PER_MINUTE)}:${String(seconds % SECONDS_PER_MINUTE).padStart(2, '0')}`
}

export const roundProgress = (search: Search, now: Date) => {
  const start = new Date(search.started_at).getTime()
  const span = new Date(search.ends_at).getTime() - start
  return span <= 0 ? 1 : Math.min(1, Math.max(0, (now.getTime() - start) / span))
}

const EVENT_LINES: Record<EngineEvent['kind'], (state: string) => string> = {
  found: (state) => `Reached ${state}`,
  checkpoint: (state) => `Checkpoint in ${state}, the search goes on from there`,
  improved: (state) => `Faster route into ${state}`,
  stuck: (state) => `No way out of ${state} yet, new search`,
  lab: (state) => `Lab run for ${state}`,
}

export const eventLine = (event: EngineEvent) => EVENT_LINES[event.kind](words(event.state))
