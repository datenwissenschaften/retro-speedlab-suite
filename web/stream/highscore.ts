import type { Board, BoardEntry } from '@shared/highscores'
import { getJson, REQUEST_TIMEOUT_MS } from './liveApi'

const SHOWN = 4
const PLAY_AT = 'games.retrospeedlab.com'

export const shownEntries = (board: Board): BoardEntry[] => {
  const ai = board.entries.find((entry) => entry.ai)
  const top = board.entries.slice(0, SHOWN)
  if (ai === undefined || top.includes(ai)) return top
  return [...top.slice(0, SHOWN - 1), ai]
}

export const hasHumanTime = (board: Board | null): board is Board => board !== null && board.humans > 0

export const invitation = (board: Board | null) => {
  if (board !== null && board.entries.length === 0) return `No time yet. Be the first to win at ${PLAY_AT}`
  if (!hasHumanTime(board)) return `No human time yet. Beat the AI at ${PLAY_AT}`
  const ai = board.entries.find((entry) => entry.ai)
  if (ai && ai.place > 1) return `Humans lead the AI · play at ${PLAY_AT}`
  return `${board.humans} ${board.humans === 1 ? 'human' : 'humans'} chasing · play at ${PLAY_AT}`
}

export const challenge = (title: string, won: boolean) => ({
  kicker: won ? 'Beat the AI' : 'Finish before the AI',
  line: `Play ${title} at ${PLAY_AT}`,
})

export const fetchBoard = (game: string) =>
  getJson<Board>(`/highscores/${encodeURIComponent(game)}`, REQUEST_TIMEOUT_MS)
