import { stopwatch } from '@shared/runtime'
import { aiEntry, fastestHuman } from './highscores'
import type { Credit } from './types'
import type { Challenge, Winner } from '@shared/highscores'

export const seasonLabel = (season: string) =>
  new Date(`${season}-01T00:00:00Z`).toLocaleDateString('en', { month: 'long', year: 'numeric', timeZone: 'UTC' })

export const challengeLeader = (challenge: Challenge) => {
  const human = fastestHuman(challenge.board)
  const ai = aiEntry(challenge.board)
  const record = ai === null ? 'The AI has not beaten it yet.' : `The AI's record is ${stopwatch(ai.seconds)}.`
  if (human === null) return `No human time this week yet. ${record}`
  return `Fastest human this week: ${human.name} in ${stopwatch(human.seconds)}. ${record}`
}

export const winnerLine = (winner: Winner) => {
  const beaten = winner.ai_seconds !== null && winner.seconds < winner.ai_seconds
  return `${winner.week}: ${winner.name} won ${winner.title} in ${stopwatch(winner.seconds)}${beaten ? ', faster than the AI' : ''}.`
}

export const championLine = (champion: Credit) => {
  const credit = `🏆 Season champion: ${champion.name}, fastest human on ${champion.won} of ${champion.boards} boards.`
  return champion.theme === null ? credit : `${credit} They picked my next bonus level's theme: ${champion.theme}.`
}
