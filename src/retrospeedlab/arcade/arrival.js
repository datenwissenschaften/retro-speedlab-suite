import { track } from './engagement.js'

const PROGRESS_EVENT = 'speedlab:progress'
const ARRIVAL_KEY = 'rsl-arrivals'
const RANK_CLICK_KEY = 'rsl-rank-click'
const SOURCE = 'www'
const STARTED = 'started'
const SAVED = 'saved'
// the www tests whose links lead here; a game started after the link is their "started" goal
const TESTS = new Map([
  ['cta_copy', ['watch_live', 'beat_the_ai']],
  ['hero_play', ['play_free', 'race_the_ai']],
  ['play_button', ['current', 'race']],
  ['board_cta', ['current', 'beat']],
  ['answer_style', ['rival', 'coach']],
])

// a promotion's link carries its post's dimensions in utm_content, the scored one last
const PROMOTIONS = new Map([
  ['bluesky', { experiment: 'bluesky_cta', dimensions: 5, variants: ['watch', 'race', 'beat', 'none'] }],
  ['youtube', { experiment: 'youtube_ending', dimensions: 2, variants: ['beat', 'race'] }],
])
const DIMENSION_SEPARATOR = '-'

const promotionArrival = (source, content) => {
  const promotion = PROMOTIONS.get(source)
  if (promotion === undefined || content === null) return null
  const dimensions = content.split(DIMENSION_SEPARATOR)
  if (dimensions.length !== promotion.dimensions) return null
  const variant = dimensions.at(-1)
  return promotion.variants.includes(variant) ? { experiment: promotion.experiment, variant } : null
}

// the hero's text and a www game page's opening have no games link of their own, so a visit that saw them adds
// their variants to every games link; a shared run's link carries the wording it was shared with, the ticker's weekly challenge link its line
const CARRIED = new Map([
  ['hero_text', ['current', 'challenge']],
  ['share_text', ['result', 'dare']],
  ['weekly_line', ['my_time', 'deadline']],
  ['game_story', ['pitch', 'story']],
])

const carriedArrivals = (params) =>
  [...CARRIED].flatMap(([experiment, variants]) => {
    const variant = params.get(experiment)
    return variants.includes(variant) ? [{ experiment, variant }] : []
  })

const linkArrival = (params) => {
  const source = params.get('utm_source')
  const experiment = params.get('utm_campaign')
  const variant = params.get('utm_content')
  if (source !== SOURCE) return promotionArrival(source, variant)
  return TESTS.get(experiment)?.includes(variant) ? { experiment, variant } : null
}

export const arrivalFrom = (search) => {
  const params = new URLSearchParams(search)
  const arrival = linkArrival(params)
  return [...(arrival === null ? [] : [arrival]), ...carriedArrivals(params)]
}

export const keepArrival = (storage, search) => {
  const arrivals = arrivalFrom(search)
  if (arrivals.length === 0) return
  storage.setItem(ARRIVAL_KEY, JSON.stringify(arrivals.map((arrival) => ({ ...arrival, reached: [] }))))
}

// each goal counts once per arrival, so a test's rates stay at most one per view
export const arrivalGoals = (storage, goal) => {
  const kept = storage.getItem(ARRIVAL_KEY)
  if (kept === null) return []
  const arrivals = JSON.parse(kept)
  const open = arrivals.filter((arrival) => !arrival.reached.includes(goal))
  const reached = (arrival) => (open.includes(arrival) ? { ...arrival, reached: [...arrival.reached, goal] } : arrival)
  storage.setItem(ARRIVAL_KEY, JSON.stringify(arrivals.map(reached)))
  return open.map(({ experiment, variant }) => ({ experiment, variant, goal, cell: `${experiment}|${variant}|${goal}` }))
}

// a click on a ranked games card leads to its game, so the first game started after it scores the card's plays
export const keepRankClick = (storage, cell) => storage.setItem(RANK_CLICK_KEY, cell)

// www's ranked links to this site carry their arm, and only the home page's boards section links here
const RANKED_LINKS = new Map([['home_sections', 'boards']])
const ARMS = ['fixed', 'adaptive', 'holdout']

export const keepRankArrival = (storage, search) => {
  const params = new URLSearchParams(search)
  for (const [surface, item] of RANKED_LINKS) {
    const arm = params.get(surface)
    if (ARMS.includes(arm)) keepRankClick(storage, `${surface}|${arm}|${item}`)
  }
}

export const rankStart = (storage) => {
  const cell = storage.getItem(RANK_CLICK_KEY)
  storage.removeItem(RANK_CLICK_KEY)
  return cell
}

const reach = (goal) => {
  for (const reached of arrivalGoals(sessionStorage, goal)) track('variant-goal', reached)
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
    keepRankArrival(sessionStorage, window.location.search)
  } catch (error) {
    console.info(`the arrival is not kept (${error.message})`)
    return
  }
  window.addEventListener(PROGRESS_EVENT, (event) => {
    if (!event.detail.playing) return
    reach(STARTED)
    const cell = rankStart(sessionStorage)
    if (cell !== null) track('rank-start', { cell })
  })
}

if (globalThis.window) arrive()
