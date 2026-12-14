import { onBeforeUnmount, onMounted, ref } from 'vue'
import { getJson, REQUEST_TIMEOUT_MS } from './liveApi'

const SCHEDULE_REFRESH_MS = 60_000
export const NEXT_SHOWS = 3

interface StreamGame {
  slug: string
  title: string
}

export interface Show {
  starts_at: string
  ends_at: string
  best_runs: boolean
  featured: StreamGame | null
  games: StreamGame[]
}

export interface StreamSchedule {
  published_at: string
  paused: boolean
  shows: Show[]
}

const time = (at: string) => new Date(at).getTime()

export const currentShow = (shows: readonly Show[], now: Date) => {
  const shown = shows.find((show) => time(show.starts_at) <= now.getTime() && now.getTime() < time(show.ends_at))
  return shown === undefined ? null : shown
}

export const nextShows = (shows: readonly Show[], now: Date, count: number) =>
  shows.filter((show) => time(show.starts_at) > now.getTime()).slice(0, count)

const either = (titles: readonly string[]) =>
  titles.length === 1 ? titles[0] : `${titles.slice(0, -1).join(', ')} or ${titles[titles.length - 1]}`

export const showTitle = (show: Show) => {
  if (show.best_runs) return 'Best runs'
  if (show.featured !== null) return show.featured.title
  return `One of ${either(show.games.map((game) => game.title))}`
}

const fetchSchedule = () => getJson<StreamSchedule>('/rotation', REQUEST_TIMEOUT_MS)

export const useSchedule = () => {
  const shows = ref<Show[]>([])
  const paused = ref(false)
  let timer: number | undefined
  const load = async () => {
    try {
      const schedule = await fetchSchedule()
      shows.value = schedule.shows
      paused.value = schedule.paused
    } catch (error) {
      console.error('The stream schedule is unavailable', error)
      shows.value = []
      paused.value = false
    }
  }
  onMounted(() => {
    load()
    timer = window.setInterval(load, SCHEDULE_REFRESH_MS)
  })
  onBeforeUnmount(() => window.clearInterval(timer))
  return { shows, paused }
}
