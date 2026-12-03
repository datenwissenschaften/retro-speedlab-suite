import type { GameEntry } from './intermission'
import { isNew } from '@shared/release'
import { getJson, REQUEST_TIMEOUT_MS } from './liveApi'

export const newGames = (games: readonly GameEntry[], now: Date) =>
  new Set(games.filter((game) => isNew(game.released, now)).map((game) => game.slug))

const BANNER_CHARACTERS = 90
const SENTENCE_END = /(?<=[.!?])\s/

export interface Release {
  slug: string
  title: string
  version: string
  pitch: string
  notes: string[]
  new_game: boolean
  at: string
}

export interface ReleaseBanner {
  key: string
  kicker: string
  title: string
  text: string
}

const clipped = (text: string) =>
  text.length <= BANNER_CHARACTERS ? text : `${text.slice(0, BANNER_CHARACTERS - 1).trimEnd()}…`

export const headline = (notes: readonly string[]) => clipped(notes[0].split(SENTENCE_END)[0])

export const releaseBanner = (release: Release): ReleaseBanner =>
  release.new_game
    ? { key: release.at, kicker: 'New game', title: release.title, text: clipped(release.pitch) }
    : {
        key: release.at,
        kicker: 'New version',
        title: `${release.title} ${release.version}`,
        text: headline(release.notes),
      }

export const releasedSince = (releases: readonly Release[], since: string) =>
  releases.filter((release) => release.at > since).reverse()

export const newestRelease = (releases: readonly Release[], since: string) => releases[0]?.at ?? since

export const fetchReleases = () => getJson<Release[]>('/games/releases', REQUEST_TIMEOUT_MS)
