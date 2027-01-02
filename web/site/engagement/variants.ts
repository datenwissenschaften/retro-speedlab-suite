import { GAMES_URL } from '@/channels'

const VARIANTS = {
  cta_copy: ['watch_live', 'beat_the_ai'],
  hero_text: ['current', 'challenge'],
  hero_play: ['play_free', 'race_the_ai'],
  play_button: ['current', 'race'],
  board_cta: ['current', 'beat'],
  answer_style: ['rival', 'coach'],
  game_story: ['pitch', 'story'],
} as const

export type Experiment = keyof typeof VARIANTS
export type VariantOf<E extends Experiment> = (typeof VARIANTS)[E][number]

const isVariant = <E extends Experiment>(experiment: E, variant: string): variant is VariantOf<E> =>
  (VARIANTS[experiment] as readonly string[]).includes(variant)

export const controlOf = <E extends Experiment>(experiment: E): VariantOf<E> => VARIANTS[experiment][0]

export const variantOf = <E extends Experiment>(variants: Record<string, string>, experiment: E) => {
  if (!(experiment in variants)) return null
  const variant = variants[experiment]
  if (!isVariant(experiment, variant)) throw new Error(`Unknown ${experiment} variant: ${variant}`)
  return variant
}

// the games site counts a game started after this link as the test's "started" goal
export const variantLink = (url: string, experiment: Experiment, variant: string) => {
  const link = new URL(url)
  link.search = new URLSearchParams({
    utm_source: 'www',
    utm_medium: 'site',
    utm_campaign: experiment,
    utm_content: variant,
  }).toString()
  return link.toString()
}

// a test whose links stay on www rides along on every games link of a visit that saw it
export const carriedLink = (url: string, carried: ReadonlyMap<Experiment, string>) => {
  const link = new URL(url)
  if (link.origin !== new URL(GAMES_URL).origin) return url
  for (const [experiment, variant] of carried) link.searchParams.set(experiment, variant)
  return link.toString()
}
