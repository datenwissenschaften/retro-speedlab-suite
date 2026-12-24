import { track } from './engagement.js'

const PROGRESS_EVENT = 'speedlab:progress'
const ARRIVAL_KEY = 'rsl-arrival-goals'
const SOURCE = 'www'
const STARTED = 'started'
const SAVED = 'saved'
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
  if (arrival !== null) storage.setItem(ARRIVAL_KEY, JSON.stringify({ ...arrival, reached: [] }))
}

// each goal counts once per arrival, so a test's rates stay at most one per view
export const arrivalGoal = (storage, goal) => {
  const kept = storage.getItem(ARRIVAL_KEY)
  if (kept === null) return null
  const arrival = JSON.parse(kept)
  if (arrival.reached.includes(goal)) return null
  storage.setItem(ARRIVAL_KEY, JSON.stringify({ ...arrival, reached: [...arrival.reached, goal] }))
  const { experiment, variant } = arrival
  return { experiment, variant, goal, cell: `${experiment}|${variant}|${goal}` }
}

const reach = (goal) => {
  const reached = arrivalGoal(sessionStorage, goal)
  if (reached !== null) track('variant-goal', reached)
}

// a run saved on the board after such a link is the test's "saved" goal
export const runSaved = () => {
  try {
    reach(SAVED)
  } catch (error) {
    console.info(`the saved run is not counted (${error.message})`)
  }
}

const arrive = () => {
  try {
    keepArrival(sessionStorage, window.location.search)
  } catch (error) {
    console.info(`the arrival is not kept (${error.message})`)
    return
  }
  window.addEventListener(PROGRESS_EVENT, (event) => {
    if (event.detail.playing) reach(STARTED)
  })
}

if (globalThis.window) arrive()
