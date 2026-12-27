const API = 'https://api.retrospeedlab.com'
const VISIT_KEY = 'rsl-visit'
const TIMEOUT_MS = 3000
const VIEW_THRESHOLD = 0.5
const MODES = ['fixed', 'adaptive', 'holdout']

export const visit = () => {
  try {
    const stored = sessionStorage.getItem(VISIT_KEY)
    if (stored !== null) return stored
    const fresh = crypto.randomUUID()
    sessionStorage.setItem(VISIT_KEY, fresh)
    return fresh
  } catch {
    return crypto.randomUUID()
  }
}

const answer = async (path) => {
  const response = await fetch(`${API}${path}`, { signal: AbortSignal.timeout(TIMEOUT_MS) })
  if (!response.ok) throw new Error(`${path} answered ${response.status}`)
  return response.json()
}

export const ranking = async (surface) => {
  try {
    const served = await answer(`/engagement/rankings/${surface}/visits/${visit()}`)
    if (!MODES.includes(served.mode) || !Array.isArray(served.items)) throw new Error(`${surface} has no known mode`)
    console.info(`${surface}: ${served.mode}, ${served.reason}`)
    return served
  } catch (error) {
    console.info(`${surface}: fixed, ranking unavailable (${error.message})`)
    return { surface, mode: 'fixed', reason: 'ranking unavailable', items: [] }
  }
}

const isMap = (value) => typeof value === 'object' && value !== null

// a shipped winner shows to everyone but is no longer a test, so it sends no views or goals
export const variants = async () => {
  try {
    const served = await answer(`/engagement/variants/visits/${visit()}`)
    if (!isMap(served.variants) || !isMap(served.shipped)) throw new Error('no variants in the answer')
    return { tested: served.variants, shipped: served.shipped }
  } catch (error) {
    console.info(`variants unavailable, every experiment shows its control (${error.message})`)
    return { tested: {}, shipped: {} }
  }
}

export const merged = (current, served) => {
  const known = [...new Set(served)].filter((item) => current.includes(item))
  return [...known, ...current.filter((item) => !known.includes(item))]
}

const loaded = () =>
  new Promise((resolve) => {
    if (document.readyState === 'complete') resolve()
    else window.addEventListener('load', resolve, { once: true })
  })

export const track = async (event, properties) => {
  await loaded()
  if (window.umami) window.umami.track(event, properties)
}

export const seen = (element, callback) => {
  const observer = new IntersectionObserver(
    (entries) => {
      if (!entries.some((entry) => entry.intersectionRatio >= VIEW_THRESHOLD)) return
      observer.disconnect()
      callback()
    },
    { threshold: VIEW_THRESHOLD },
  )
  observer.observe(element)
}
