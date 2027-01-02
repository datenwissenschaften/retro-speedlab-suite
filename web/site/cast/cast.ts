import { parse } from 'yaml'
import COLLECTION from '../../../src/retrospeedlab/games/collection.yaml?raw'

export interface Hero {
  number: number
  slug: string
  title: string
  hero: string
  story: string
  hook: string
}

const heroOf = ({ number, slug, title, hero, story, hook }: Hero): Hero => ({ number, slug, title, hero, story, hook })

// the stories stay fixed in the collection, so the page reads them at build time and never waits for the API
export const CAST: Hero[] = (parse(COLLECTION) as { games: Hero[] }).games
  .map(heroOf)
  .sort((first, second) => first.number - second.number)

export const castHero = (slug: string) => {
  const hero = CAST.find((candidate) => candidate.slug === slug)
  if (hero === undefined) throw new Error(`No hero for ${slug}`)
  return hero
}

export const roomLine = (hero: Hero) => `Room ${hero.number} · ${hero.hero}`
