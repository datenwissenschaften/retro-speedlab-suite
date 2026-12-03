import { Gamepad2, Radio } from 'lucide-vue-next'
import { GAMES_URL, TWITCH_URL } from '@/channels'
import type { VariantOf } from '@/engagement/variants'

// The navigation's main button: the stream for "Watch live", the games for "Beat the AI".
const ACTIONS = {
  watch_live: { label: 'Watch live', href: TWITCH_URL, event: 'twitch-click', icon: Radio },
  beat_the_ai: { label: 'Beat the AI', href: GAMES_URL, event: 'games-click', icon: Gamepad2 },
} as const

export const callToAction = (variant: VariantOf<'cta_copy'>) => ACTIONS[variant]
