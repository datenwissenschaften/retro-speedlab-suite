import { abTest, fetched } from './challenge.js'
import { clock } from './clock.js'
import { startsLine } from './race_hour.js'

// ▲ marks a time to beat, ● marks a race at a set hour, as on www
const MARKERS = { daily: '▲', weekly: '▲', race: '●' }
const EVENTS = { daily: 'Play daily', weekly: 'Play weekly', race: 'Play race hour' }
const PATHS = ['/daily', '/challenge', '/race-hour']
const WEEKLY_LINK = `[data-umami-event="${EVENTS.weekly}"]`
const DEADLINE = 'deadline'
export const WEEKLY_LINE = { experiment: 'weekly_line', choices: ['my_time', DEADLINE] }
const RANGE = { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit', hourCycle: 'h23', timeZoneName: 'short' }

export const myTime = (board) => {
  const mine = board.entries.find((entry) => entry.ai)
  return mine === undefined ? 'No time from me yet' : `My time: ${clock(mine.seconds)}`
}

// the weekly challenge ends Sunday 23:59 UTC, so the deadline wording names the day
export const weeklyLine = (wording, board) => {
  if (wording !== DEADLINE) return myTime(board)
  const mine = board.entries.find((entry) => entry.ai)
  return mine === undefined ? 'Fastest by Sunday gets a shout-out' : `Beat my ${clock(mine.seconds)} by Sunday`
}

export const tickerItems = (daily, weekly, race, hours, wording) =>
  [
    daily === null ? null : { key: 'daily', label: `Daily #${daily.number}`, board: daily.board, line: myTime(daily.board) },
    weekly === null ? null : { key: 'weekly', label: 'Weekly challenge', board: weekly.board, line: weeklyLine(wording, weekly.board) },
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

// the weekly item's link carries its wording, so the game started after the click counts for it
const weeklyTest = (test, list) => {
  const link = list.querySelector(WEEKLY_LINK)
  if (link === null) return
  link.href = test.tag(link.getAttribute('href'))
  test.view(link)
}

const showTicker = async (ticker) => {
  const [results, test] = await Promise.all([Promise.allSettled(PATHS.map(fetched)), abTest(WEEKLY_LINE)])
  const [daily, weekly, race] = results.map(settled)
  const items = tickerItems(daily, weekly, race, new Intl.DateTimeFormat('en', RANGE), test.variant)
  if (items.length === 0) return
  const list = ticker.querySelector('.ticker-list')
  list.replaceChildren(...items.map(entry))
  weeklyTest(test, list)
  ticker.addEventListener('click', (event) => {
    if (event.target.closest(WEEKLY_LINK)) test.goal('play')
  })
  const copy = list.cloneNode(true)
  copy.classList.add('ticker-copy')
  copy.setAttribute('aria-hidden', 'true')
  copy.querySelectorAll('a').forEach((link) => (link.tabIndex = -1))
  list.after(copy)
  ticker.hidden = false
}

const ticker = globalThis.document?.querySelector('.ticker')
if (ticker) showTicker(ticker)
