import type { Board, BoardEntry } from '@shared/highscores'
import { stopwatch } from '@shared/runtime'
import { getJson, REQUEST_TIMEOUT_MS } from './liveApi'

export interface PlayerRecord {
  key: string
  text: string
}

const fastestHuman = (board: Board): BoardEntry | null => board.entries.find((entry) => !entry.ai) ?? null

// The first answered poll only marks the records that were there; a faster human time after that is new,
// and a new game version opens a new board.
export const newPlayerRecords = (boards: Board[], seen: Map<string, number>, loaded: boolean): PlayerRecord[] =>
  boards.flatMap((board) => {
    const best = fastestHuman(board)
    if (best === null) return []
    const boardKey = `${board.game}@${board.version}`
    const before = seen.get(boardKey)
    seen.set(boardKey, Math.min(before ?? best.frames, best.frames))
    if (!loaded || (before !== undefined && best.frames >= before)) return []
    return [
      {
        key: `player-${boardKey}-${best.frames}`,
        text: `${best.name} set the human record in ${board.title}: ${stopwatch(best.seconds)}`,
      },
    ]
  })

export const fetchBoards = () => getJson<Board[]>('/highscores', REQUEST_TIMEOUT_MS)
