import { counted, plural, words } from '@shared/naming'
import { stopwatch } from '@shared/runtime'
import { levelOf, levelsBeaten, searchedState } from '@shared/speedrun'
import type { Objective, Speedrun } from '@shared/types'

const clock = new Intl.DateTimeFormat('en-GB', { timeZone: 'UTC', hour: '2-digit', minute: '2-digit' })

export const clockTime = (at: string) => clock.format(new Date(at))

const MINUTE_MS = 60_000
const MINUTES_PER_HOUR = 60

const sinceText = (at: string, now: Date) => {
  const minutes = Math.max(0, Math.floor((now.getTime() - new Date(at).getTime()) / MINUTE_MS))
  const hours = Math.floor(minutes / MINUTES_PER_HOUR)
  return hours ? `${hours} h ${minutes % MINUTES_PER_HOUR} min` : `${minutes} min`
}

const DAY_MS = 86_400_000
const day = new Intl.DateTimeFormat('en-GB', { timeZone: 'UTC', day: 'numeric', month: 'short' })

const overADay = (at: string, now: Date) => now.getTime() - new Date(at).getTime() >= DAY_MS

const stuckFor = (since: string, now: Date) =>
  overADay(since, now) ? `since ${day.format(new Date(since))}` : `for ${sinceText(since, now)}`

const recordCame = (at: string, now: Date) =>
  overADay(at, now) ? `on ${day.format(new Date(at))}` : `${sinceText(at, now)} ago`

export type StatusTone = 'search' | 'stuck' | 'lab' | 'won'

export const beatenText = (previous: Speedrun | null, run: Speedrun | null) =>
  previous?.game && run?.game && previous.game.id === run.game.id && !previous.won && run.won
    ? `${run.game.title} beaten from power-on in ${stopwatch(run.seconds)}`
    : null

const lastRecord = (run: Speedrun, now: Date) => {
  const history = run.history ?? []
  if (history.length < 2) return ''
  const [previous, latest] = history.slice(-2)
  if (latest.seconds >= previous.seconds) return ''
  const cut = (previous.seconds - latest.seconds).toFixed(2)
  return ` The last record came ${recordCame(latest.at, now)}, ${cut} s faster.`
}
export const statusLine = (run: Speedrun, lab: boolean, now: Date): { tone: StatusTone; text: string } => {
  const state = words(searchedState(run))
  if (lab) return { tone: 'lab', text: `Claude's lab team is improving the AI while the search waits in ${state}.` }
  if (run.won)
    return {
      tone: 'won',
      text: `Beaten from power-on in ${stopwatch(run.seconds)}.${lastRecord(run, now)} Now the AI hunts for fewer frames.`,
    }
  if (run.stuck) {
    const tries = `${run.stuck.searches} ${run.stuck.searches === 1 ? 'try' : 'tries'}`
    const distance = run.closest?.[run.stuck.state]
    const best = distance === undefined ? '' : `, at best ${counted(distance, 'frame')} before the goal`
    return {
      tone: 'stuck',
      text: `Stuck in ${words(run.stuck.state)} ${stuckFor(run.stuck.since, now)} after ${tries}${best}. The lab team steps in if it stays stuck.`,
    }
  }
  return {
    tone: 'search',
    text: `Searching ${state}: ${levelsBeaten(run)} ${plural(run.levels.length, 'level')} cleared, the proven run is at ${stopwatch(run.seconds)}.`,
  }
}

export const levelBest = (run: Speedrun, state: string) => {
  const level = levelOf(run, state) ?? state
  const split = run.splits.find((candidate) => candidate.level === level)
  if (split) return split.level_seconds
  const practice = run.practice?.[level]
  return practice?.beaten ? practice.seconds : null
}

export const savedLine = (seconds: number) => `−${seconds.toFixed(2)} s cut`

export const visibleRows = <Row extends { current: boolean }>(rows: Row[], count: number) => {
  const current = Math.max(
    0,
    rows.findIndex((row) => row.current),
  )
  const start = Math.max(0, Math.min(current - Math.floor(count / 2), rows.length - count))
  return rows.slice(start, start + count)
}

export const goalOf = (run: Speedrun, state: string) => run.goals?.[state] ?? `Clear ${words(state)}`

export const nextState = (run: Speedrun, state: string) => {
  const states = [...(run.opening ? [run.opening] : []), ...run.levels.flatMap((level) => level.states)]
  const index = states.indexOf(state)
  return index < 0 ? null : (states[index + 1] ?? null)
}

export const objectives = (run: Speedrun) => {
  const given = (level: Objective['level']) =>
    run.won ? undefined : run.objectives?.find((objective) => objective.level === level)?.text
  const state = searchedState(run)
  const next = nextState(run, state)
  return [
    { label: 'Game', text: given('game') ?? (run.won ? 'Find fewer frames' : 'Reach the ending') },
    {
      label: 'Level',
      text: given('level') ?? `${run.won ? 'Shorten' : 'Beat'} ${levelOf(run, state) ?? words(state)}`,
    },
    { label: 'Now', text: given('state') ?? goalOf(run, state) },
    { label: 'Next', text: next ? goalOf(run, next) : 'Reach the ending' },
  ]
}
