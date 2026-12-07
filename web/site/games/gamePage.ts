import type { LabGame } from './types'

export const gamePageTitle = (game: Pick<LabGame, 'title' | 'genre'>) =>
  `${game.title}: an AI speedruns this ${game.genre.toLowerCase()}`
