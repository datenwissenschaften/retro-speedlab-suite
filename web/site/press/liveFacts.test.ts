import { describe, expect, it } from 'vitest'
import type { Board } from '@shared/highscores'
import type { LabGame } from '@/games/types'
import { liveFacts } from './liveFacts'

const game = (won: boolean | null) => ({ run: won === null ? null : { won } }) as LabGame
const board = (humans: number) => ({ humans, entries: [] }) as unknown as Board

describe('live press facts', () => {
  it('counts the games, the AI wins and the human runs', () => {
    expect(liveFacts([game(true), game(false), game(null)], [board(2), board(5)])).toEqual([
      { label: 'Games', value: '3' },
      { label: 'Beaten by the AI', value: '1' },
      { label: 'Human runs on the boards', value: '7' },
    ])
  })

  it('shows a dash for every number the API could not send', () => {
    expect(liveFacts(null, null).map((fact) => fact.value)).toEqual(['—', '—', '—'])
  })
})
