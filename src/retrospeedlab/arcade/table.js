import { clock } from './clock.js'

const ROWS = 5
const OPEN = { kind: 'open', place: '--', name: 'Your name here', time: '-:--.--' }

// my row is the record to beat; only real players fill the rest, and open slots invite the next one
export const tableRows = (board) => {
  const mine = board.entries.filter((entry) => entry.ai)
  const players = board.entries.filter((entry) => !entry.ai).slice(0, ROWS - mine.length)
  const shown = [...mine, ...players].sort((one, other) => one.place - other.place)
  const rows = shown.map((entry) => ({
    kind: entry.ai ? 'record' : 'player',
    place: `#${entry.place}`,
    name: entry.ai ? 'Record to beat' : entry.name,
    time: clock(entry.seconds),
  }))
  return [...rows, ...Array.from({ length: ROWS - rows.length }, () => OPEN)]
}
