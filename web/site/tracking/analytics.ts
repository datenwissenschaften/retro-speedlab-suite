type AnalyticsPayload = Record<string, string | number | boolean | null | undefined>
type PendingEvent = {
  eventName: string
  eventData?: AnalyticsPayload
}

declare global {
  interface Window {
    umami?: {
      track: (eventName: string, eventData?: AnalyticsPayload) => void
      identify: (visitor: string) => void
    }
  }
}

const umamiDisabledKey = 'umami.disabled'
const umamiHostname = 'www.retrospeedlab.com'
const umamiScript = 'https://tracking.datenwissenschaften.com/script.js'
const umamiWebsiteId = '58b97674-084c-480a-baf5-be0737dd2796'

export const loadUmami = () => {
  if (window.location.hostname !== umamiHostname) return

  const setting = new URLSearchParams(window.location.search).get('umami')
  if (setting === 'off') localStorage.setItem(umamiDisabledKey, '1')
  if (setting === 'on') localStorage.removeItem(umamiDisabledKey)
  if (localStorage.getItem(umamiDisabledKey) === '1') return

  const script = document.createElement('script')
  script.defer = true
  script.src = umamiScript
  script.dataset.websiteId = umamiWebsiteId
  document.head.appendChild(script)
}

const pendingEvents: PendingEvent[] = []
let flushTimer: number | undefined
let flushAttempts = 0
const maxFlushAttempts = 20

const flushPendingEvents = () => {
  if (typeof window === 'undefined') return

  if (!window.umami) {
    flushAttempts += 1
    if (flushAttempts >= maxFlushAttempts && flushTimer !== undefined) {
      window.clearInterval(flushTimer)
      flushTimer = undefined
    }
    return
  }

  while (pendingEvents.length > 0) {
    const event = pendingEvents.shift()
    if (event) {
      window.umami.track(event.eventName, event.eventData)
    }
  }

  if (flushTimer !== undefined) {
    window.clearInterval(flushTimer)
    flushTimer = undefined
  }
}

export const track = (eventName: string, eventData?: AnalyticsPayload) => {
  if (typeof window === 'undefined') return

  if (window.umami) {
    window.umami.track(eventName, eventData)
    return
  }

  pendingEvents.push({ eventName, eventData })

  if (flushTimer === undefined) {
    flushAttempts = 0
    flushTimer = window.setInterval(flushPendingEvents, 500)
  }
}

const identifyTries = 20
const identifyWaitMs = 500

const identifyWithin = (visitor: string, tries: number) => {
  if (tries === 0) return
  if (window.umami) {
    window.umami.identify(visitor)
    return
  }
  window.setTimeout(() => identifyWithin(visitor, tries - 1), identifyWaitMs)
}

export const identify = (visitor: string) => identifyWithin(visitor, identifyTries)
