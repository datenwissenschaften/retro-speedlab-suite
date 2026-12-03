import {
  BookOpen,
  Cloud,
  Coffee,
  Gamepad2,
  Github,
  MessageCircle,
  Newspaper,
  Store,
  Twitch,
  Youtube,
} from 'lucide-vue-next'
import type { LabGame } from '@/games/types'
import {
  BLUESKY_URL,
  DISCORD_URL,
  DOCS_URL,
  GAMES_URL,
  GITHUB_URL,
  ITCH_URL,
  KOFI_URL,
  TWITCH_URL,
  YOUTUBE_URL,
} from '@/channels'
import { beaten } from '@/press/liveFacts'

export const BIO_SOURCE = 'links'
const CALM_LINE = 'Original 8-bit games, speedrun live by an AI'

export const BIO_LINKS = [
  { label: 'Play the games', href: GAMES_URL, event: 'games-click', icon: Gamepad2 },
  { label: 'Watch live on Twitch', href: TWITCH_URL, event: 'twitch-click', icon: Twitch },
  { label: 'Join the Discord', href: DISCORD_URL, event: 'discord-click', icon: MessageCircle },
  { label: 'YouTube', href: YOUTUBE_URL, event: 'youtube-click', icon: Youtube },
  { label: 'Bluesky', href: BLUESKY_URL, event: 'bluesky-click', icon: Cloud },
  { label: 'itch.io', href: ITCH_URL, event: 'itch-click', icon: Store },
  { label: 'Press kit', href: '/press', event: 'press-click', icon: Newspaper },
  { label: 'Docs (For Engineers)', href: DOCS_URL, event: 'docs-click', icon: BookOpen },
  { label: 'GitHub', href: GITHUB_URL, event: 'github-click', icon: Github },
  { label: 'Support on Ko-fi', href: KOFI_URL, event: 'kofi-click', icon: Coffee },
]

export const liveLine = (games: LabGame[] | null) =>
  games?.length ? `${beaten(games)} of ${games.length} games beaten by the AI` : CALM_LINE
