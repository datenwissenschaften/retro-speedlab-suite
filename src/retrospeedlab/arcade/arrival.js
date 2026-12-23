import { track } from './engagement.js'

const PROGRESS_EVENT = 'speedlab:progress'
const ARRIVAL_KEY = 'rsl-arrival'
const SOURCE = 'www'
const STARTED = 'started'
// the www tests whose links lead here; a game started after the link is their "started" goal
const TESTS = new Map([
  ['cta_copy', ['watch_live', 'beat_the_ai']],
  ['hero_play', ['play_free', 'race_the_ai']],
  ['play_button', ['current', 'race']],
  ['board_cta', ['current', 'beat']],
])

export const arrivalFrom = (search) => {
  const params = new URLSearchParams(search)
  const experiment = params.get('utm_campaign')
  const variant = params.get('utm_content')
  if (params.get('utm_source') !== SOURCE || !TESTS.get(experiment)?.includes(variant)) return null
  return { experiment, variant }
}

export const keepArrival = (storage, search) => {
  const arrival = arrivalFrom(search)
  if (arrival !== null) storage.setItem(ARRIVAL_KEY, JSON.stringify({ ...arrival, started: false }))
}

// one start per arrival, so a test's started rate stays at most one per view
export const startedGoal = (storage) => {
  const kept = storage.getItem(ARRIVAL_KEY)
  if (kept === null) return null
  const arrival = JSON.parse(kept)
  if (arrival.started) return null
  storage.setItem(ARRIVAL_KEY, JSON.stringify({ ...arrival, started: true }))
  const { experiment, variant } = arrival
  return { experiment, variant, goal: STARTED, cell: `${experiment}|${variant}|${STARTED}` }
}

const arrive = () => {
  try {
    keepArrival(sessionStorage, window.location.search)
  } catch (error) {
    console.info(`the arrival is not kept (${error.message})`)
    return
  }
  window.addEventListener(PROGRESS_EVENT, (event) => {
    if (!event.detail.playing) return
    const goal = startedGoal(sessionStorage)
    if (goal !== null) track('variant-goal', goal)
  })
}

if (globalThis.window) arrive()
