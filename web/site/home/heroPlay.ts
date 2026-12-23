import { GAMES_URL } from '@/channels'
import type { VariantOf } from '@/engagement/variants'

const LABELS = { play_free: 'Play free', race_the_ai: 'Race the AI' } as const

// utm_content carries the label, so Umami counts the visits each label brings to the games.
export const heroPlay = (variant: VariantOf<'hero_play'>) => {
  const href = new URL(`${GAMES_URL}/`)
  href.search = new URLSearchParams({ utm_source: 'www', utm_campaign: 'hero', utm_content: variant }).toString()
  return { label: LABELS[variant], href: href.toString() }
}
