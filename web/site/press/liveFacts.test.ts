import { describe, expect, it } from 'vitest'
import type { Board } from '@shared/highscores'
import type { Insights } from '@/data/types'
import type { LabGame } from '@/games/types'
import { liveFacts } from './liveFacts'

const game = (won: boolean | null) => ({ run: won === null ? null : { won } }) as LabGame
const board = (humans: number) => ({ humans, entries: [] }) as unknown as Board
const insights = { games: [{ lab_runs: 1200 }, { lab_runs: 3 }] } as Insights

describe('live press facts', () => {
  it('counts the games, the AI wins, the human runs and the lab runs', () => {
    expect(liveFacts([game(true), game(false), game(null)], [board(2), board(5)], insights)).toEqual([
      { label: 'Games', value: '3' },
      { label: 'Beaten by the AI', value: '1' },
      { label: 'Human runs on the boards', value: '7' },
      { label: 'Lab runs by the agents', value: '1,203' },
    ])
  })

  it('shows a dash for every number the API could not send', () => {
    expect(liveFacts(null, null, null).map((fact) => fact.value)).toEqual(['—', '—', '—', '—'])
  })
})
