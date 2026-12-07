import { stopwatch } from '@shared/runtime'
import { GAMES_URL } from '@/channels'
import type { Chapter, LabGame, RunSummary } from './types'

const NUMBER_DIGITS = 2
const STEPS: Record<string, number> = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }

export const coverUrl = (slug: string) => `${GAMES_URL}/${slug}/cover.png`

export const movieUrl = (slug: string) => `${GAMES_URL}/${slug}/movie.route`

export const filmstripUrl = (slug: string) => `${GAMES_URL}/${slug}/filmstrip.png`

export const playUrl = (slug: string) => `${GAMES_URL}/${slug}/`

export const gamePath = (slug: string) => `/games/${slug}`

export const gamePageTitle = (game: LabGame) => `${game.title}: an AI speedruns this ${game.genre.toLowerCase()}`

export const gameNumber = (game: LabGame) => `#${String(game.number).padStart(NUMBER_DIGITS, '0')}`

export const labNumber = (game: LabGame) => `RetroSpeedLab24 ${gameNumber(game)}`

const capitalized = (word: string) => word.charAt(0).toUpperCase() + word.slice(1)

export const genreFamily = (genre: string) => capitalized(genre.trim().split(/\s+/).slice(-1)[0])

export const genreFamilies = (games: readonly LabGame[]) => {
  const families = games.map((game) => genreFamily(game.genre))
  return [...new Set(families)]
    .map((family) => ({ family, count: families.filter((each) => each === family).length }))
    .sort((first, second) => second.count - first.count || first.family.localeCompare(second.family))
}

export const gamesInFamily = (games: readonly LabGame[], family: string | null) =>
  family === null ? [...games] : games.filter((game) => genreFamily(game.genre) === family)

const majorRelease = (version: string) => `${version.split('.')[0]}.0`

export const noRecordYet = (game: LabGame) => `No AI record yet for ${majorRelease(game.version)}`

export const runStatus = (game: LabGame) => {
  const run = game.run
  if (run === null) return noRecordYet(game)
  if (run.won) return `Beaten in ${stopwatch(run.seconds)}`
  return `${run.levels_cleared} of ${run.levels} levels cleared`
}

type RunGame = LabGame & { run: RunSummary }

const hasRun = (game: LabGame): game is RunGame => game.run !== null

const lastSearched = (games: LabGame[]): RunGame | undefined =>
  games.filter(hasRun).sort((first, second) => Date.parse(second.run.updated_at) - Date.parse(first.run.updated_at))[0]

export const defaultGame = (games: LabGame[]) =>
  games.find((game) => game.live) ?? games.find((game) => game.searching) ?? lastSearched(games) ?? games[0] ?? null

export const pickedGame = (games: LabGame[], requested: string | null) =>
  requested === null ? defaultGame(games) : (games.find((game) => game.slug === requested) ?? null)

const counted = (count: number, word: string) => `${count} ${word}${count === 1 ? '' : 's'}`

export const behindLine = (labRuns: number, notes: number, sprites: number) =>
  (
    [
      [labRuns, 'lab run'],
      [notes, 'note'],
      [sprites, 'sprite'],
    ] as const
  )
    .filter(([count]) => count > 0)
    .map(([count, word]) => counted(count, word))
    .join(' · ')

export const openChapter = (game: LabGame): Chapter => (game.run === null ? 'game' : 'run')

export const steppedIndex = (key: string, index: number, count: number) => {
  if (key === 'Home') return 0
  if (key === 'End') return count - 1
  if (!(key in STEPS)) return null
  return (index + STEPS[key] + count) % count
}
