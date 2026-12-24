import type { Board, BoardEntry } from '@shared/highscores'

const PODIUM = 3
const ARCADE_ROWS = 4
const FEWEST_OPEN = 2
const HUNDREDTHS = 100
const FLOAT_TOLERANCE = 1e-6

const hundredths = (seconds: number) => Math.floor(seconds * HUNDREDTHS + FLOAT_TOLERANCE)

const gap = (first: number, second: number) =>
  (Math.abs(hundredths(first) - hundredths(second)) / HUNDREDTHS).toFixed(2)

const plural = (count: number, word: string) => `${count} ${word}${count === 1 ? '' : 's'}`

export const aiEntry = (board: Board) => board.entries.find((entry) => entry.ai) ?? null

export const fastestHuman = (board: Board) => board.entries.find((entry) => !entry.ai) ?? null

export const shownEntries = (board: Board): BoardEntry[] => {
  const podium = board.entries.slice(0, PODIUM)
  const ai = aiEntry(board)
  return ai === null || podium.includes(ai) ? podium : [...podium, ai]
}

// real humans only; the rest of the table stays open as YOUR NAME HERE slots
export const arcadeRows = (board: Board) => {
  const humans = board.entries.filter((entry) => !entry.ai).slice(0, ARCADE_ROWS - FEWEST_OPEN + 1)
  return { record: aiEntry(board), humans, open: Math.max(FEWEST_OPEN, ARCADE_ROWS - humans.length) }
}

export const featuredBoards = (boards: readonly Board[], liveGame: string | null, count: number): Board[] => {
  const top = boards.slice(0, count)
  const live = boards.find((board) => board.game === liveGame)
  return live === undefined || top.includes(live) ? top : [...top.slice(0, count - 1), live]
}

export const rivalry = (board: Board) => {
  const ai = aiEntry(board)
  const human = fastestHuman(board)
  if (ai === null && human === null) return 'Nobody has won yet. Be the first.'
  if (ai === null) return `The AI has not won yet. ${plural(board.humans, 'human')} on the board.`
  if (human === null) return 'Only the AI has won. Be the first human.'
  if (ai.place === 1) return `The AI leads the fastest human by ${gap(human.seconds, ai.seconds)} s.`
  return `${plural(ai.place - 1, 'human')} ahead of the AI.`
}
