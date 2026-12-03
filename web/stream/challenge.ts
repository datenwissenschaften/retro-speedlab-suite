import type { Challenge, Winner } from '@shared/highscores'
import { getJson, REQUEST_TIMEOUT_MS } from './liveApi'
import { stopwatch } from '@shared/runtime'

export const challengeLine = (challenge: Challenge) => {
  const human = challenge.board.entries.find((entry) => !entry.ai)
  if (human) return `Fastest human: ${human.name} ${stopwatch(human.seconds)}`
  const ai = challenge.board.entries.find((entry) => entry.ai)
  if (ai) return `No human time yet · AI ${stopwatch(ai.seconds)}`
  return 'No time yet · be the first'
}

export const shoutOutText = (winner: Winner) => {
  const beaten = winner.ai_seconds !== null && winner.seconds < winner.ai_seconds
  return `${winner.name} won ${winner.title} in ${stopwatch(winner.seconds)}${beaten ? ', faster than the AI' : ''}`
}

export const fetchChallenge = () => getJson<Challenge>('/challenge', REQUEST_TIMEOUT_MS)
