import { API } from './account.js'
import { fetched, showBanner } from './challenge.js'

export const LIVE_LINE = 'Race hour live now, race the AI'
const HOURS = { weekday: 'short', hour: 'numeric', minute: '2-digit' }

export const startsLine = (race, hours) => (race.live ? LIVE_LINE : `Starts ${hours.format(new Date(race.starts))}`)

export const raceLine = (race, game) => (race.live && race.board.game === game ? LIVE_LINE : null)

export const showRace = async (line) => {
  try {
    const response = await fetch(`${API}/race-hour`)
    if (!response.ok) return
    const shown = raceLine(await response.json(), line.dataset.race)
    line.textContent = shown === null ? '' : shown
    line.hidden = shown === null
  } catch (error) {
    if (!(error instanceof TypeError)) throw error
  }
}

const showRaceBanner = async (banner) => {
  const race = await fetched('/race-hour')
  showBanner(banner, 'Race hour', race.board, startsLine(race, new Intl.DateTimeFormat([], HOURS)))
}

const line = globalThis.document?.querySelector('[data-race]')
if (line) showRace(line)
const banner = globalThis.document?.querySelector('[data-challenge="race"]')
if (banner) showRaceBanner(banner)
