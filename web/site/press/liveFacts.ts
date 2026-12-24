import type { Board } from '@shared/highscores'
import { countLabel } from '@shared/naming'
import type { LabGame } from '@/games/types'

const UNKNOWN = '—'

export const beaten = (games: LabGame[]) => games.filter((game) => game.run?.won).length

const shown = <T>(data: T | null, count: (data: T) => number) => (data === null ? UNKNOWN : countLabel(count(data)))

export const liveFacts = (games: LabGame[] | null, boards: Board[] | null) => [
  { label: 'Games', value: shown(games, (all) => all.length) },
  { label: 'Beaten by the AI', value: shown(games, beaten) },
  {
    label: 'Human runs on the boards',
    value: shown(boards, (all) => all.reduce((sum, board) => sum + board.humans, 0)),
  },
]
