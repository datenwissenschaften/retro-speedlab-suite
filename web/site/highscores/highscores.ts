import type { Board, BoardEntry, HumanPlays } from '@shared/highscores'

const PODIUM = 3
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

export const featuredBoards = (boards: readonly Board[], liveGame: string | null, count: number): Board[] => {
  const top = boards.slice(0, count)
  const live = boards.find((board) => board.game === liveGame)
  return live === undefined || top.includes(live) ? top : [...top.slice(0, count - 1), live]
}

const played = (plays: HumanPlays) => plays.all_time.campaign + plays.all_time.endless

export const humanPlays = (board: Board) => {
  const { plays = null, itch_plays: itchPlays = null } = board
  const itch = itchPlays === null ? '' : ` Plays on itch.io: ${played(itchPlays).toLocaleString('en')}.`
  if (plays === null) return `Human plays are not counted yet.${itch}`
  return `Played ${plural(played(plays), 'time')} by humans · ${plural(plays.all_time.won, 'campaign win')}.${itch}`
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
