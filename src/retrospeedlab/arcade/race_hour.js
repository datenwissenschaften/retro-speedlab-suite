import { API } from './account.js'

export const LIVE_LINE = 'Race hour live now, race the AI'

export const startsLine = (race, hours) => (race.live ? LIVE_LINE : hours.formatRange(new Date(race.starts), new Date(race.ends)))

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

const line = globalThis.document?.querySelector('[data-race]')
if (line) showRace(line)
