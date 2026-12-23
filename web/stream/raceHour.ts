import { onBeforeUnmount, onMounted, ref } from 'vue'
import type { Board, Winner } from '@shared/highscores'
import { counted } from '@shared/naming'
import { stopwatch } from '@shared/runtime'
import { getJson, REQUEST_TIMEOUT_MS } from './liveApi'

export interface RaceHour {
  day: string
  starts: string
  ends: string
  live: boolean
  board: Board
  previous: Winner | null
}

const RACE_MS = 60_000
const PLAY_AT = 'games.retrospeedlab.com'
const CLOCK_START = 11
const CLOCK_END = 16

const utcClock = (moment: string) => new Date(moment).toISOString().slice(CLOCK_START, CLOCK_END)

export const raceTitle = (race: RaceHour) =>
  race.live ? `Race hour · live now · ${race.board.title}` : `Race hour · ${race.board.title}`

export const raceLine = (race: RaceHour) => {
  if (race.live) {
    const racers = race.board.humans === 0 ? 'Be the first racer' : counted(race.board.humans, 'racer')
    return `${racers} · race the AI at ${PLAY_AT}`
  }
  const next = `Next race at ${utcClock(race.starts)} UTC`
  if (race.previous === null) return next
  return `${next} · last won by ${race.previous.name} in ${stopwatch(race.previous.seconds)}`
}

export const racingGame = (race: RaceHour | null) => (race !== null && race.live ? race.board.game : null)

export const useRaceHour = () => {
  const race = ref<RaceHour | null>(null)
  let timer: number | undefined
  const load = async () => {
    try {
      race.value = await getJson<RaceHour>('/race-hour', REQUEST_TIMEOUT_MS)
    } catch (error) {
      console.error(error)
    }
  }
  onMounted(() => {
    load()
    timer = window.setInterval(load, RACE_MS)
  })
  onBeforeUnmount(() => window.clearInterval(timer))
  return race
}
