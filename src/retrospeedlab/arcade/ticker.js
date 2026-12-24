import { fetched } from './challenge.js'
import { clock } from './clock.js'
import { startsLine } from './race_hour.js'

// ▲ marks a time to beat, ● marks a race at a set hour, as on www
const MARKERS = { daily: '▲', weekly: '▲', race: '●' }
const EVENTS = { daily: 'Play daily', weekly: 'Play weekly', race: 'Play race hour' }
const PATHS = ['/daily', '/challenge', '/race-hour']
const RANGE = { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit', hourCycle: 'h23', timeZoneName: 'short' }

export const myTime = (board) => {
  const mine = board.entries.find((entry) => entry.ai)
  return mine === undefined ? 'No time from me yet' : `My time: ${clock(mine.seconds)}`
}

export const tickerItems = (daily, weekly, race, hours) =>
  [
    daily === null ? null : { key: 'daily', label: `Daily #${daily.number}`, board: daily.board, line: myTime(daily.board) },
    weekly === null ? null : { key: 'weekly', label: 'Weekly challenge', board: weekly.board, line: myTime(weekly.board) },
    race === null ? null : { key: 'race', label: 'Race hour', board: race.board, line: startsLine(race, hours) },
  ].filter((item) => item !== null)

const part = (text, className) => Object.assign(document.createElement('span'), { textContent: text, className })

const entry = (item) => {
  const link = Object.assign(document.createElement('a'), { className: 'ticker-item', href: `${item.board.game}/` })
  link.dataset.umamiEvent = EVENTS[item.key]
  link.dataset.umamiEventGame = item.board.game
  const marker = part(MARKERS[item.key], 'ticker-mark')
  marker.setAttribute('aria-hidden', 'true')
  link.append(marker, part(item.label, 'ticker-label'), part(item.board.title, 'ticker-title'), part(item.line, 'ticker-line'))
  const row = document.createElement('li')
  row.append(link)
  return row
}

// a challenge that does not load is left out, so the ticker shows what is there
const settled = (result) => (result.status === 'fulfilled' ? result.value : null)

const showTicker = async (ticker) => {
  const [daily, weekly, race] = (await Promise.allSettled(PATHS.map(fetched))).map(settled)
  const items = tickerItems(daily, weekly, race, new Intl.DateTimeFormat('en', RANGE))
  if (items.length === 0) return
  const list = ticker.querySelector('.ticker-list')
  list.replaceChildren(...items.map(entry))
  const copy = list.cloneNode(true)
  copy.classList.add('ticker-copy')
  copy.setAttribute('aria-hidden', 'true')
  copy.querySelectorAll('a').forEach((link) => (link.tabIndex = -1))
  list.after(copy)
  ticker.hidden = false
}

const ticker = globalThis.document?.querySelector('.ticker')
if (ticker) showTicker(ticker)
