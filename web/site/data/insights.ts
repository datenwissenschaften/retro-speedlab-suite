import type { GameInsight } from './types'

export const wonGames = (games: GameInsight[]) => games.filter((game) => game.won).length

export const savedSinceFirstClears = (games: GameInsight[]) => {
  const saved = games.flatMap((game) =>
    game.saved_since_first_clear_seconds === null ? [] : [game.saved_since_first_clear_seconds],
  )
  return saved.length ? saved.reduce((total, seconds) => total + seconds, 0) : null
}

export const shippedChanges = (games: GameInsight[]) => games.reduce((total, game) => total + game.lab_deployed, 0)
