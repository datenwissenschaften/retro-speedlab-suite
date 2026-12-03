import type { Speedrun } from './types'

export const runDescription = (run: Speedrun) => {
  if (!run.game) return null
  const category = run.game.category ? ` (${run.game.category})` : ''
  return `An AI designed ${run.game.title}, an original 8-bit game, and an AI speedruns it${category} from power-on. It tries millions of inputs from save states, keeps the fastest way through every part of a level and proves the whole run by replaying it frame-exact. Then it goes looking for fewer frames. Three RetroSpeedLab24 games are searched at once and take turns live on Twitch.`
}

const RUN_COPY = 'The whole proven run plays here from power-on the moment it is rendered.'

export interface WaitingCard {
  kicker: string
  title: string
  copy: string
  running: boolean
}

export const NEXT_GAME: WaitingCard = {
  kicker: 'Next game',
  title: 'The next game is in development',
  copy: 'An AI is designing a new 8-bit game. Its speedrun starts here, live, as soon as the game is playable.',
  running: false,
}

export const waitingCard = (run: Speedrun | null, activity: string): WaitingCard =>
  run
    ? { kicker: activity, title: 'The AI keeps running', copy: runDescription(run) ?? RUN_COPY, running: true }
    : NEXT_GAME
